from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from importlib.util import find_spec
from io import BytesIO
import json
from math import isclose
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
from unittest import skipUnless
from unittest.mock import Mock, patch

from django.test import SimpleTestCase
from PIL import Image

from recognition import engine
from recognition.errors import RecognitionError
from recognition.images import decode_upload


def encoded_image(fmt, size=(300, 260), **kwargs):
    with BytesIO() as encoded:
        Image.new("RGB", size, "#4c8938").save(encoded, format=fmt, **kwargs)
        return encoded.getvalue()


class ImageTests(SimpleTestCase):
    def assert_decode_error(self, data, expected_code):
        with self.assertRaises(RecognitionError) as raised:
            decode_upload(data)
        self.assertEqual(raised.exception.code, expected_code)

    def test_decodes_supported_formats_as_clean_rgb(self):
        for fmt in ("JPEG", "PNG", "WEBP"):
            with self.subTest(fmt=fmt):
                image = decode_upload(encoded_image(fmt))
                self.assertEqual((image.mode, image.size, image.info), ("RGB", (300, 260), {}))

    def test_exif_orientation_is_applied(self):
        exif = Image.Exif()
        exif[274] = 6
        image = decode_upload(encoded_image("JPEG", exif=exif))
        self.assertEqual(image.size, (260, 300))
        self.assertEqual(len(image.getexif()), 0)

    def test_rejects_empty_invalid_and_truncated_inputs(self):
        for data in (b"", b"invalid", encoded_image("JPEG")[:-20], encoded_image("PNG")[:100]):
            with self.subTest(size=len(data)):
                self.assert_decode_error(data, "invalid_image")

    def test_rejects_unsupported_pixel_and_edge_limits(self):
        self.assert_decode_error(encoded_image("BMP"), "unsupported_format")
        self.assert_decode_error(encoded_image("PNG", (223, 300)), "image_too_small")
        self.assert_decode_error(encoded_image("PNG", (4001, 4000)), "pixel_limit")

    def test_rejects_multiple_frames(self):
        other_frame = Image.new("RGB", (300, 260), "red")
        image = encoded_image("PNG", save_all=True, append_images=[other_frame], duration=100)
        self.assert_decode_error(image, "animated_image")


class EngineTests(SimpleTestCase):
    def test_artifact_manifest_and_label_pin(self):
        with TemporaryDirectory() as temp:
            directory = Path(temp)
            shutil.copyfile(engine.ARTIFACTS / "metadata.json", directory / "metadata.json")
            shutil.copyfile(engine.ARTIFACTS / "species.json", directory / "species.json")
            (directory / "best_model.safetensors").write_bytes(b"unverified")
            with self.assertRaisesRegex(ValueError, "checkpoint integrity"):
                engine.verified_artifacts(directory)
            (directory / "species.json").write_text("[]")
            with self.assertRaisesRegex(ValueError, "frozen vocabulary"):
                engine.verified_artifacts(directory)
            (directory / "metadata.json").write_text("{}")
            with self.assertRaisesRegex(ValueError, "reviewed manifest"):
                engine.verified_artifacts(directory)

    def test_local_weights_match_the_manifest_when_provisioned(self):
        manifest = json.loads((engine.ARTIFACTS / "metadata.json").read_text())
        self.assertEqual(sha256((engine.ARTIFACTS / "metadata.json").read_bytes()).hexdigest(), engine.MANIFEST_SHA256)
        self.assertEqual(sha256((engine.ARTIFACTS / "species.json").read_bytes()).hexdigest(), manifest["species_sha256"])
        if (engine.ARTIFACTS / "best_model.safetensors").is_file():
            _, labels, data = engine.verified_artifacts(engine.ARTIFACTS)
            self.assertEqual(len(labels), 10)
            self.assertEqual(len(data), 6182904)

    def test_stable_ranking_and_finite_scores(self):
        labels = json.loads((engine.ARTIFACTS / "species.json").read_text())
        self.assertEqual([row["class_index"] for row in engine.top_three([0.1] * 10, labels)], [0, 1, 2])
        for scores in ([0.1] * 9, [float("nan")] + [0.1] * 9, [0.2] * 10):
            with self.subTest(scores=scores), self.assertRaises(RecognitionError):
                engine.top_three(scores, labels)

    def test_initializes_once_for_concurrent_callers(self):
        instance = Mock(device="cpu", initialization_ms=1)
        with (
            patch.object(engine, "RecognitionEngine", return_value=instance) as create,
            patch.object(engine, "_engine", None),
            patch.object(engine, "_initialization_failed", False),
            ThreadPoolExecutor(max_workers=4) as pool,
        ):
            self.assertEqual(list(pool.map(engine.get_engine, ["cpu"] * 8)), [instance] * 8)
            create.assert_called_once_with("cpu")
            with self.assertRaises(RecognitionError):
                engine.get_engine("mps")

    def test_failed_initialization_is_cached(self):
        with (
            patch.object(engine, "RecognitionEngine", side_effect=ValueError("private detail")) as create,
            patch.object(engine, "_engine", None),
            patch.object(engine, "_initialization_failed", False),
            self.assertLogs(engine.__name__, level="WARNING") as logs,
        ):
            for _ in range(2):
                with self.assertRaises(RecognitionError) as raised:
                    engine.get_engine("cpu")
                self.assertEqual(raised.exception.code, "recognition_unavailable")
            create.assert_called_once_with("cpu")
        self.assertNotIn("private detail", logs.output[0])


@skipUnless(
    find_spec("torch") and (engine.ARTIFACTS / "best_model.safetensors").is_file(),
    "Native parity requires the optional recognition environment and local checkpoint",
)
class NativeParityTests(SimpleTestCase):
    def test_generated_image_matches_the_frozen_cpu_reference(self):
        reference = json.loads(Path(__file__).with_name("parity_reference.json").read_text())
        width, height = 301, 239
        pixels = bytes(
            (x * 13 + y * 17 + channel * 47 + (x // 19) * 29) % 256
            for y in range(height)
            for x in range(width)
            for channel in range(4)
        )
        with BytesIO() as encoded:
            Image.frombytes("RGBA", (width, height), pixels).save(encoded, format="PNG")
            data = encoded.getvalue()
        self.assertEqual(sha256(data).hexdigest(), reference["fixture_sha256"])

        model = engine.RecognitionEngine("cpu")
        tensor = model.preprocess(data)
        scores = model.scores(tensor)
        self.assertEqual(model.identity, reference["model"])
        self.assertEqual(model.torch.get_num_threads(), reference["cpu_threads"])
        self.assertEqual(sha256(tensor.numpy().tobytes()).hexdigest(), reference["tensor_sha256"])
        self.assertTrue(
            all(isclose(actual, expected, rel_tol=1e-5, abs_tol=1e-6)
                for actual, expected in zip(scores, reference["scores"], strict=True))
        )
        predictions = model.recognize(data)
        self.assertEqual(predictions, model.recognize(data))
        self.assertEqual([row["class_index"] for row in predictions], reference["order"])
        self.assertEqual([row["scientific_name"] for row in predictions], reference["names"])
