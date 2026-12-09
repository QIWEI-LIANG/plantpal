from contextlib import closing
import os
from pathlib import Path
import sqlite3

from django.core.management.base import BaseCommand, CommandError
from django.db import connection

from plants.catalog import CatalogConflict, sync_catalog


class Command(BaseCommand):
    help = "Back up the current SQLite database, then apply the reviewed care catalog in place."

    def add_arguments(self, parser):
        parser.add_argument("--backup", required=True, type=Path, help="New SQLite backup file (path must not exist)")

    def handle(self, *args, backup, **options):
        source = Path(connection.settings_dict["NAME"])
        if connection.vendor != "sqlite" or not source.is_file():
            raise CommandError("The configured SQLite database must exist before updating the catalog.")
        backup = backup.expanduser().resolve()
        try:
            # Exclusive creation protects existing files and keeps the private snapshot owner-only.
            fd = os.open(backup, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            os.close(fd)
        except OSError as error:
            raise CommandError(f"Cannot create a new backup at {backup}: {error}") from error

        try:
            with (
                closing(sqlite3.connect(source.resolve().as_uri() + "?mode=ro", uri=True)) as origin,
                closing(sqlite3.connect(backup)) as destination,
            ):
                origin.backup(destination)
                if destination.execute("PRAGMA quick_check").fetchall() != [("ok",)]:
                    raise CommandError("The SQLite backup failed its integrity check.")
        except (sqlite3.Error, CommandError) as error:
            backup.unlink()
            raise CommandError(f"SQLite backup failed: {error}") from error

        self.stdout.write(f"Backup: {backup}")
        try:
            added, updated = sync_catalog(revise=True)
        except CatalogConflict as error:
            raise CommandError(str(error)) from error
        self.stdout.write(self.style.SUCCESS(f"Created {added} guides and updated {updated} guides."))
