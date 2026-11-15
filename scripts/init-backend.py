"""Initialize local configuration and data without replacing existing values."""
import os
from pathlib import Path
import subprocess
import sys

from django.core.management.utils import get_random_secret_key
from dotenv import dotenv_values, set_key


def main():
    backend = Path(__file__).resolve().parent.parent / "backend"
    env_file = backend / ".env"
    try:
        with env_file.open("x", encoding="utf-8") as handle:
            os.chmod(env_file, 0o600)
            handle.write((backend / ".env.example").read_text(encoding="utf-8"))
        print("Created backend/.env", flush=True)
    except FileExistsError:
        print("Keeping existing backend/.env", flush=True)

    if not dotenv_values(env_file).get("DJANGO_SECRET_KEY"):
        set_key(str(env_file), "DJANGO_SECRET_KEY", get_random_secret_key())
        print("Generated DJANGO_SECRET_KEY (value hidden)", flush=True)

    for args in [("migrate",), ("seed_plants",), ("check",)]:
        subprocess.run(
            [sys.executable, str(backend / "manage.py"), *args],
            cwd=backend,
            check=True,
        )


if __name__ == "__main__":
    main()
