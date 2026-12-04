from django.core.management.base import BaseCommand
from plants.catalog import sync_catalog

class Command(BaseCommand):
    help = "Add missing plant species; never overwrite existing or user-owned data."

    def handle(self, *args, **options):
        added, _ = sync_catalog()
        self.stdout.write(self.style.SUCCESS(f"Added {added} species; existing species were preserved."))
