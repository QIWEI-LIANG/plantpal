from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from community.models import Friendship, Notification, Post
from plants.catalog import CATALOG, CatalogConflict, sync_catalog
from plants.models import CareLog, PlantAccess, PlantSpecies, UserPlant


class CatalogTests(TestCase):
    def test_update_is_idempotent_and_preserves_existing_records(self):
        starter_slugs = {"monstera", "pothos", "peace", "snake", "rubber", "zz"}
        for entry in CATALOG:
            if entry["slug"] in starter_slugs:
                PlantSpecies.objects.create(slug=entry["slug"], scientific=entry["scientific"], color="#123456")
        unrelated = PlantSpecies.objects.create(slug="custom", scientific="Plantago major", name={"en": "Custom"})
        before_keys = dict(PlantSpecies.objects.values_list("slug", "pk"))
        user, caretaker = [get_user_model().objects.create_user(username=name) for name in ("owner", "helper")]
        pot = UserPlant.objects.create(
            owner=user, species=PlantSpecies.objects.get(slug="monstera"), nickname="Original", location="Desk",
        )
        PlantAccess.objects.create(plant=pot, caretaker=caretaker)
        CareLog.objects.create(plant=pot, actor=user, role="owner", observation="damp", outcome="skipped")
        Friendship.objects.create(user_low=user, user_high=caretaker, requester=user, status="accepted")
        Post.objects.create(author=user, title="Existing post", body="Preserve it")
        Notification.objects.create(recipient=caretaker, sender=user, plant=pot, message="Check the soil")
        personal_models = (get_user_model(), UserPlant, PlantAccess, CareLog, Friendship, Post, Notification)
        before = {model: list(model.objects.values()) for model in personal_models}

        self.assertEqual(sync_catalog(revise=True), (4, 6))
        self.assertEqual(sync_catalog(revise=True), (0, 0))
        self.assertEqual(PlantSpecies.objects.count(), 11)
        self.assertEqual(
            dict(PlantSpecies.objects.filter(slug__in=before_keys).values_list("slug", "pk")),
            before_keys,
        )
        for species in PlantSpecies.objects.filter(slug__in=starter_slugs):
            self.assertEqual(species.color, "#123456")
        unrelated.refresh_from_db()
        self.assertEqual(unrelated.name, {"en": "Custom"})
        self.assertEqual({model: list(model.objects.values()) for model in personal_models}, before)

    def test_conflicts_roll_back_the_catalog_update(self):
        for slug, scientific in (("jade", "Different species"), ("admin-jade", " Crassula ovata ")):
            with self.subTest(slug=slug):
                existing = PlantSpecies.objects.create(slug=slug, scientific=scientific)
                with self.assertRaises(CatalogConflict):
                    sync_catalog(revise=True)
                self.assertEqual(list(PlantSpecies.objects.values_list("slug", flat=True)), [slug])
                existing.delete()

    def test_public_care_and_authenticated_add_for_all_ten(self):
        sync_catalog()
        guest = APIClient()
        owner = get_user_model().objects.create_user(username="owner")
        signed_in = APIClient()
        signed_in.force_authenticate(owner)
        for entry in CATALOG:
            with self.subTest(slug=entry["slug"]):
                species = PlantSpecies.objects.get(slug=entry["slug"])
                response = guest.get(f"/api/species/{species.pk}/")
                self.assertEqual(response.status_code, 200)
                guide = response.data
                data = guide["tip"]["guide"]
                for field in (guide["name"], guide["tip"], guide["light"], guide["water"], guide["difficulty"], guide["check"],
                              *(data[key] for key in ("soil", "temperature", "humidity", "fertilization", "problems", "safety"))):
                    self.assertTrue(field["zh"])
                    self.assertTrue(field["en"])
                self.assertTrue(all(item["accessed"] and item["url"].startswith("https://") for item in data["sources"]))
                self.assertTrue(data["sources"])
                self.assertEqual(guide["scientific"], entry["scientific"])
                payload = {"species": species.pk, "nickname": "Fixture", "location": "Test shelf"}
                self.assertEqual(guest.post("/api/plants/", payload, format="json").status_code, 403)
                result = signed_in.post("/api/plants/", payload, format="json")
                self.assertEqual(result.status_code, 201, result.data)
                self.assertEqual(result.data["species"]["id"], species.pk)
        self.assertEqual(UserPlant.objects.count(), 10)
