from io import StringIO
import json
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import Client, TestCase, override_settings

from plants.models import PlantSpecies, UserPlant
from recognition import middleware
from recognition.engine import ARTIFACTS
from recognition.errors import unavailable
from recognition.images import MAX_FILE_BYTES
from recognition.species import assign_species_ids

URL = "/api/recognition/"


def upload(data=b"test image bytes", name="plant.png"):
    return SimpleUploadedFile(name, data, content_type="image/png")


@override_settings(PLANTPAL_RECOGNITION_ENABLED=True)
class RecognitionAPITests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_plants", stdout=StringIO())
        cls.user = get_user_model().objects.create_user(username="recognition-tester")

    def setUp(self):
        self.client = Client(enforce_csrf_checks=True)
        self.csrf = self.client.get("/api/auth/csrf/").json()["csrfToken"]
        self.engine = Mock(
            identity={"id": "local-test-model", "version": "test", "checkpoint_sha256": "test"},
            device="cpu",
        )
        self.predictions = [
            {"rank": 1, "class_index": 0, "scientific_name": "Monstera deliciosa", "common_name": "Swiss cheese plant", "model_score": 0.7},
            {"rank": 2, "class_index": 4, "scientific_name": "Aloe vera", "common_name": "Aloe vera", "model_score": 0.2},
            {"rank": 3, "class_index": 3, "scientific_name": "Dracaena trifasciata", "common_name": "Snake plant", "model_score": 0.1},
        ]
        self.engine.recognize.return_value = self.predictions
        engine_factory = patch("recognition.views.get_engine", return_value=self.engine)
        self.get_engine = engine_factory.start()
        self.addCleanup(engine_factory.stop)

    def post(self, data, **headers):
        return self.client.post(URL, data, HTTP_X_CSRFTOKEN=self.csrf, **headers)

    def assert_error(self, response, status, code):
        self.assertEqual(response.status_code, status, response.content)
        self.assertEqual(response["Cache-Control"], "no-store")
        self.assertTrue(response["X-Request-ID"])
        error = response.json()["error"]
        self.assertEqual(error["code"], code)
        self.assertEqual(set(error["message"]), {"zh", "en"})

    def test_capability_and_disabled_post_do_not_load_model(self):
        self.assertEqual(self.client.get(URL).json(), {"enabled": True})
        with self.settings(PLANTPAL_RECOGNITION_ENABLED=False):
            self.assertEqual(self.client.get(URL).json(), {"enabled": False})
            self.assert_error(self.post({"image": upload()}), 404, "recognition_disabled")
        self.get_engine.assert_not_called()

    def test_guest_suggestions_are_read_only(self):
        response = self.post({"image": upload()})
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(response["Cache-Control"], "no-store")
        body = response.json()
        self.assertEqual(response["X-Request-ID"], body["request_id"])
        self.assertEqual(body["recognition_status"], "suggestions_only")
        self.assertEqual(body["score_kind"], "uncalibrated_softmax")
        self.assertIs(body["user_confirmation_required"], True)
        self.assertIsNone(body["confirmed_species"])
        self.assertEqual(body["vocabulary_size"], 10)
        self.assertEqual(
            [row["species_id"] for row in body["predictions"]],
            [PlantSpecies.objects.get(slug=slug).pk for slug in ("monstera", "aloe", "snake")],
        )
        self.engine.recognize.assert_called_once_with(b"test image bytes")
        self.assertEqual(UserPlant.objects.count(), 0)
        self.assertEqual(PlantSpecies.objects.count(), 10)

    def test_real_primary_keys_and_missing_or_mismatched_records(self):
        labels = json.loads((ARTIFACTS / "species.json").read_text())
        predictions = assign_species_ids(labels)
        expected_slugs = ["monstera", "pothos", "peace", "snake", "aloe", "spider", "rubber", "fiddle-leaf-fig", "zz", "jade"]
        expected_zh = ["龟背竹", "绿萝", "白掌", "虎皮兰", "芦荟", "吊兰", "橡皮树", "琴叶榕", "金钱树", "玉树"]
        self.assertEqual([row["name"]["zh"] for row in predictions], expected_zh)
        self.assertEqual([row["name"]["en"] for row in predictions], [row["common_name"] for row in labels])
        self.assertEqual([row["species_id"] for row in predictions], [PlantSpecies.objects.get(slug=slug).pk for slug in expected_slugs])
        PlantSpecies.objects.filter(slug="monstera").update(scientific="Different taxon")
        PlantSpecies.objects.filter(slug__in=["aloe", "snake", "spider", "fiddle-leaf-fig", "jade"]).delete()
        response = self.post({"image": upload()}).json()["predictions"]
        self.assertEqual([row["species_id"] for row in response], [None] * 3)
        self.assertEqual([row["name"]["zh"] for row in response], ["龟背竹", "芦荟", "虎皮兰"])
        unmapped = [row for row in assign_species_ids(labels) if row["species_id"] is None]
        self.assertEqual([row["name"]["zh"] for row in unmapped], ["龟背竹", "虎皮兰", "芦荟", "吊兰", "琴叶榕", "玉树"])

    def test_authenticated_request_still_requires_csrf(self):
        self.client.force_login(self.user)
        self.csrf = self.client.get("/api/auth/csrf/").json()["csrfToken"]
        self.assertEqual(self.client.post(URL, {"image": upload()}).status_code, 403)
        self.assertEqual(self.post({"image": upload()}).status_code, 200)
        self.get_engine.assert_called_once_with("cpu")

    def test_anonymous_missing_invalid_and_cross_origin_csrf(self):
        self.assert_error(self.client.post(URL, {"image": upload()}), 403, "permission_denied")
        self.assert_error(
            self.client.post(URL, {"image": upload()}, HTTP_X_CSRFTOKEN="invalid"),
            403, "permission_denied",
        )
        self.assert_error(self.post({"image": upload()}, HTTP_ORIGIN="http://example.invalid"), 403, "permission_denied")
        self.get_engine.assert_not_called()

    def test_multiple_or_unexpected_form_parts(self):
        for data in (
            {},
            {"image": [upload(), upload()]},
            {"other": upload()},
            {"image": [upload(), "extra"]},
            {"image": upload(), "extra": "field"},
        ):
            with self.subTest(fields=list(data)):
                self.assert_error(self.post(data), 400, "image_required")
        self.get_engine.assert_not_called()

    def test_body_and_file_limits_and_subsequent_recovery(self):
        self.assert_error(self.post({"image": upload(b"a" * (MAX_FILE_BYTES + 1))}), 413, "file_too_large")
        self.assert_error(self.post({"image": upload(b"a" * (middleware.MAX_REQUEST_BYTES + 1))}), 413, "request_too_large")
        self.get_engine.assert_not_called()
        self.assertEqual(self.post({"image": upload()}).status_code, 200)

    def test_multipart_and_length_rejected_before_parsing(self):
        self.assert_error(self.client.post(URL, "{}", content_type="application/json"), 415, "multipart_required")
        self.assert_error(self.client.post(URL, "{}", content_type="multipart/form-data", CONTENT_LENGTH=""), 411, "length_required")
        self.assert_error(self.client.post(URL, "{}", content_type="multipart/form-data", CONTENT_LENGTH="wrong"), 400, "invalid_request")
        self.get_engine.assert_not_called()

    def test_boundary_error_uses_application_error_envelope(self):
        response = self.client.post(URL, "body", content_type="multipart/form-data", HTTP_X_CSRFTOKEN=self.csrf)
        self.assert_error(response, 400, "parse_error")
        self.get_engine.assert_not_called()

    def test_upload_larger_than_django_memory_threshold_never_reaches_disk(self):
        data = b"a" * MAX_FILE_BYTES
        with TemporaryDirectory() as temp, self.settings(FILE_UPLOAD_TEMP_DIR=temp, FILE_UPLOAD_MAX_MEMORY_SIZE=1):
            with patch("django.core.files.uploadhandler.TemporaryFileUploadHandler.new_file") as disk:
                self.assertEqual(self.post({"image": upload(data)}).status_code, 200)
            disk.assert_not_called()
        self.engine.recognize.assert_called_once_with(data)

    def test_busy_unavailable_and_recovery(self):
        with middleware._requests:
            response = self.post({"image": upload()})
        self.assert_error(response, 429, "service_busy")
        self.assertEqual(response["Retry-After"], "1")
        self.get_engine.side_effect = unavailable()
        self.assert_error(self.post({"image": upload()}), 503, "recognition_unavailable")
        self.get_engine.side_effect = None
        self.assertEqual(self.post({"image": upload()}).status_code, 200)
