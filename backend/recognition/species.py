import json

from plants.catalog import CATALOG
from plants.models import PlantSpecies

from .engine import ARTIFACTS

CATALOG_BY_SCIENTIFIC = {entry["scientific"]: entry for entry in CATALOG}
CLASS_GUIDES = {
    (label["class_index"], label["scientific_name"]): CATALOG_BY_SCIENTIFIC[label["scientific_name"]]
    for label in json.loads((ARTIFACTS / "species.json").read_text(encoding="utf-8"))
}


def assign_species_ids(predictions):
    entries = [CLASS_GUIDES[(row["class_index"], row["scientific_name"])] for row in predictions]
    slugs = {entry["slug"] for entry in entries}
    species_ids = {
        (slug, scientific): pk
        for slug, scientific, pk in PlantSpecies.objects.filter(slug__in=slugs).values_list("slug", "scientific", "pk")
    }
    return [
        dict(row, name=entry["name"], species_id=species_ids.get((entry["slug"], entry["scientific"])))
        for row, entry in zip(predictions, entries, strict=True)
    ]
