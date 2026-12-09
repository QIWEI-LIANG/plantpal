# Phase 9B runtime setup

The verified target is macOS arm64 with CPython 3.11.18. The recognition process uses PlantPal's existing Django settings and local port 8000. The existing frontend server can proxy requests to it. The Identify page still offers local preview and manual guides.

## Prepare the optional environment

From the repository root, for a fresh checkout with Python 3.11 already available:

```sh
python3.11 -m venv backend/.venv-recognition
backend/.venv-recognition/bin/python -m pip --isolated install -r backend/requirements-recognition-lock-macos-arm64.txt
backend/.venv-recognition/bin/python -m pip check
```

On the audited machine `backend/.venv/bin/python` can provide Python 3.11 for the `-m venv` step. The environment and model path are ignored by Git. On the Phase 9B workspace both are already provisioned. Use the separate [hashed lock](../backend/requirements-recognition-lock-macos-arm64.txt) to reproduce all 33 application and inference dependency pins from PyPI. The baseline `backend/.venv`, its requirements and the user's configuration retain their existing setup.

For a fresh local checkout, provision the authorized Phase 5C artifact under `backend/recognition/artifacts/best_model.safetensors`. Use the existing local copy from the Lab and verify it before and after provisioning. The following command refuses to overwrite an existing destination:

```sh
backend/.venv-recognition/bin/python - <<'PY'
from hashlib import sha256
from pathlib import Path

source = Path("/Users/qiweiliang/Projects/PlantPal-Recognition-Lab/outputs/phase5c/mobilenet_v3_small/best_model.safetensors")
destination = Path("backend/recognition/artifacts/best_model.safetensors")
expected = (6182904, "7fd1bdc3ee6609160c148d9a246e408904696302ab012510f1d5e23fd42ae81b")
data = source.read_bytes()
if (len(data), sha256(data).hexdigest()) != expected:
    raise SystemExit("Source checkpoint failed verification")
with destination.open("xb") as stream:
    stream.write(data)
if (destination.stat().st_size, sha256(destination.read_bytes()).hexdigest()) != expected:
    raise SystemExit("Destination checkpoint failed verification")
PY
```

The artifact is provisioned for local noncommercial coursework. Keep it out of Git and distribution. The manifest and frozen labels travel with the code. The model loads offline from the local checkpoint after verification. [Modification notice and license](recognition-provenance/NOTICE.md)

## Startup, verification and rollback

Stop any backend using port 8000 with **Ctrl+C** in its terminal. Start CPU recognition from the repository root:

```sh
PLANTPAL_RECOGNITION_ENABLED=true PLANTPAL_RECOGNITION_DEVICE=cpu pnpm dev:recognition
```

For the optional MPS profile on the verified Apple Silicon target:

```sh
PYTORCH_ENABLE_MPS_FALLBACK=0 PLANTPAL_RECOGNITION_ENABLED=true PLANTPAL_RECOGNITION_DEVICE=mps pnpm dev:recognition
```

`pnpm dev:recognition` explicitly selects `backend/.venv-recognition` and starts Django with `--noreload`. It reads PlantPal's existing `backend/.env`. Process environment values take precedence. The feature defaults to false and the device to CPU. Explicit MPS requires an available MPS backend. A failed model initialization returns 503 and requires a backend restart after correcting the configuration or checkpoint.

In a second terminal, run `pnpm dev` for the existing Vite app and proxy on port 5173. Check capability with `curl http://127.0.0.1:5173/api/recognition/` or call port 8000 directly. A successful enabled capability probe reports `{"enabled":true}`. The first POST initializes the model. [Request and response contract](phase9b_api_contract.md)

Use **Ctrl+C** to stop each process. For rollback, stop the active worker and start the original backend:

```sh
PLANTPAL_RECOGNITION_ENABLED=false pnpm dev:backend
```

The normal baseline command still selects `backend/.venv`. Capability returns `{"enabled":false}` and the POST returns 404. Rollback requires no database work.

## Repeat the backend checks

```sh
PLANTPAL_RECOGNITION_ENABLED=false pnpm check:backend
PLANTPAL_RECOGNITION_ENABLED=false pnpm test:backend
backend/.venv-recognition/bin/python -m pip check
PLANTPAL_RECOGNITION_ENABLED=true backend/.venv-recognition/bin/python backend/manage.py check
PLANTPAL_RECOGNITION_ENABLED=true backend/.venv-recognition/bin/python backend/manage.py test accounts plants community recognition
```

The tests use Django's isolated test database. The optional CPU golden fixture runs when native Torch and the checkpoint are present. Disk-upload tests use isolated temporary directories. [Phase 9B engineering results](phase9b_backend_integration.md)
