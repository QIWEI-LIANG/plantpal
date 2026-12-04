from plants.models import PlantSpecies

APP_SLUGS = {
    "Monstera deliciosa": "monstera",
    "Epipremnum aureum": "pothos",
    "Spathiphyllum wallisii": "peace",
    "Dracaena trifasciata": "snake",
    "Ficus elastica": "rubber",
    "Zamioculcas zamiifolia": "zz",
}


def assign_species_ids(predictions):
    slugs = {APP_SLUGS[p["scientific_name"]] for p in predictions if p["scientific_name"] in APP_SLUGS}
    species_ids = {
        scientific: pk
        for slug, scientific, pk in PlantSpecies.objects.filter(slug__in=slugs).values_list("slug", "scientific", "pk")
        if APP_SLUGS.get(scientific) == slug
    }
    return [dict(prediction, species_id=species_ids.get(prediction["scientific_name"])) for prediction in predictions]
