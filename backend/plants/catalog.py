import json
from pathlib import Path

from django.db import transaction

from .models import PlantSpecies

CATALOG = json.loads(Path(__file__).with_name("seed_data.json").read_text(encoding="utf-8"))
EDITORIAL_FIELDS = ("name", "difficulty", "light", "water", "check_guidance", "tip")


class CatalogConflict(ValueError):
    """A target slug or scientific name belongs to another catalog record."""


@transaction.atomic
def sync_catalog(*, revise=False):
    existing = list(PlantSpecies.objects.all())
    by_slug = {species.slug: species for species in existing}
    added = updated = 0

    for entry in CATALOG:
        slug, scientific = entry["slug"], entry["scientific"]
        species = by_slug.get(slug)
        if revise and (
            (species is not None and species.scientific != scientific)
            or any(
                other.slug != slug and other.scientific.strip().casefold() == scientific.casefold()
                for other in existing
            )
        ):
            raise CatalogConflict(f"Conflicting catalog identity for {slug} ({scientific}).")
        if species is None:
            PlantSpecies.objects.create(**entry)
            added += 1
        elif revise:
            changes = {
                field: entry[field]
                for field in EDITORIAL_FIELDS
                if getattr(species, field) != entry[field]
            }
            if changes:
                PlantSpecies.objects.filter(pk=species.pk).update(**changes)
                updated += 1

    return added, updated
