"""Verified local inference. ML imports are deferred until initialization."""

from hashlib import sha256
import json
import logging
import math
import os
from pathlib import Path
from threading import Lock
from time import perf_counter

from .errors import RecognitionError, busy, unavailable
from .images import decode_upload

ARTIFACTS = Path(__file__).resolve().parent / "artifacts"
MANIFEST_SHA256 = "458aeb2815ee536fe84eaeeadb1889ffe1162f6db2cf4896a1725506487ab2d8"
VOCABULARY_SIZE = 10
CPU_THREADS = 2
logger = logging.getLogger(__name__)


def verified_artifacts(directory):
    manifest_blob = (directory / "metadata.json").read_bytes()
    if sha256(manifest_blob).hexdigest() != MANIFEST_SHA256:
        raise ValueError("Recognition model manifest differs from the reviewed manifest")
    manifest = json.loads(manifest_blob)
    label_blob = (directory / "species.json").read_bytes()
    if sha256(label_blob).hexdigest() != manifest["species_sha256"]:
        raise ValueError("Recognition labels differ from the frozen vocabulary")
    labels = json.loads(label_blob)
    if [label["class_index"] for label in labels] != list(range(VOCABULARY_SIZE)):
        raise ValueError("Recognition class indices are out of order")
    with (directory / "best_model.safetensors").open("rb") as stream:
        weights = stream.read(manifest["bytes"] + 1)
    if len(weights) != manifest["bytes"] or sha256(weights).hexdigest() != manifest["checkpoint_sha256"]:
        raise ValueError("Recognition checkpoint integrity check failed")
    return manifest, labels, weights


def top_three(scores, labels):
    if (
        len(scores) != VOCABULARY_SIZE
        or any(not math.isfinite(score) or not 0 <= score <= 1 for score in scores)
        or not math.isclose(sum(scores), 1, rel_tol=0, abs_tol=1e-6)
    ):
        raise unavailable()
    order = sorted(range(VOCABULARY_SIZE), key=lambda index: (-scores[index], index))[:3]
    return [
        {
            "rank": rank,
            "class_index": index,
            "scientific_name": labels[index]["scientific_name"],
            "common_name": labels[index]["common_name"],
            "model_score": scores[index],
        }
        for rank, index in enumerate(order, 1)
    ]


class RecognitionEngine:
    def __init__(self, device, directory=ARTIFACTS):
        started = perf_counter()
        if device not in ("cpu", "mps"):
            raise ValueError("Choose cpu or mps")
        if device == "mps" and os.environ.get("PYTORCH_ENABLE_MPS_FALLBACK") == "1":
            raise ValueError("MPS requires CPU fallback to be disabled")
        manifest, self.labels, weights = verified_artifacts(directory)

        import torch
        from safetensors.torch import load
        import timm
        from torchvision import transforms
        from torchvision.transforms import InterpolationMode

        if device == "mps" and not torch.backends.mps.is_available():
            raise RuntimeError("The requested MPS device is unavailable")
        torch.set_num_threads(CPU_THREADS)

        model = timm.create_model(manifest["architecture"], pretrained=False, num_classes=VOCABULARY_SIZE)
        state = load(weights)
        expected = model.state_dict()
        if state.keys() != expected.keys() or any(
            tensor.shape != expected[key].shape or tensor.dtype != expected[key].dtype
            for key, tensor in state.items()
        ):
            raise ValueError("Checkpoint tensor keys, shapes or dtypes differ from the model")
        model.load_state_dict(state, strict=True)
        self.model = model.to(device=device, dtype=torch.float32).eval().requires_grad_(False)
        self.torch = torch
        self.device = device
        self.identity = {key: manifest[key] for key in ("id", "version", "checkpoint_sha256")}
        profile = manifest["preprocessing"]
        self.transform = transforms.Compose([
            transforms.Resize(
                profile["resize_short_edge"], interpolation=InterpolationMode.BILINEAR,
                antialias=profile["antialias"],
            ),
            transforms.CenterCrop(profile["crop_size"]),
            transforms.ToTensor(),
            transforms.Normalize(profile["mean"], profile["std"]),
        ])
        self._inference_lock = Lock()
        self.initialization_ms = (perf_counter() - started) * 1000

    def preprocess(self, data):
        return self.transform(decode_upload(data)).unsqueeze(0)

    def scores(self, inputs):
        with self.torch.inference_mode():
            logits = self.model(inputs.to(device=self.device, dtype=self.torch.float32))
            if logits.shape != (1, VOCABULARY_SIZE) or not logits.isfinite().all().item():
                raise unavailable()
            return logits.softmax(1)[0].cpu().tolist()

    def recognize(self, data):
        if not self._inference_lock.acquire(blocking=False):
            raise busy()
        try:
            inputs = self.preprocess(data)
            return top_three(self.scores(inputs), self.labels)
        except RecognitionError:
            raise
        except Exception as exc:
            logger.warning("Recognition inference failed (%s)", type(exc).__name__)
            raise unavailable() from None
        finally:
            self._inference_lock.release()


_initialization_lock = Lock()
_engine = None
_initialization_failed = False


def get_engine(device):
    global _engine, _initialization_failed
    with _initialization_lock:
        if _initialization_failed:
            raise unavailable()
        if _engine is None:
            try:
                _engine = RecognitionEngine(device)
            except Exception as exc:
                _initialization_failed = True
                logger.warning("Recognition initialization failed (%s)", type(exc).__name__)
                raise unavailable() from None
            logger.info("Recognition initialized on %s in %.1f ms", device, _engine.initialization_ms)
        if _engine.device != device:
            raise unavailable()
        return _engine
