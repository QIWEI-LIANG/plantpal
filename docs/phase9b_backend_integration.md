# Phase 9B local recognition backend

Date 2026-12-04, Asia/Shanghai. **Accepted for the local coursework backend.** Workspace `/Users/qiweiliang/Documents/GitHub/plantpal`, branch `feature/local-plant-recognition`, original baseline `6144e78750f05fff84c9cfbd7d9296594d526478`. The four reviewed Phase 9A files are in local commit `d683f61b33df743e9cc0fbf3bda0a8c5742f65dd`.

## Backend changes

- `GET /api/recognition/` reports configuration without loading ML packages. Enabled POSTs use the application's DRF session and CSRF checks, including for guests. The response carries three ranked hypotheses and requires explicit user confirmation. Recognition does not persist an image, species decision or pot. [API contract](phase9b_api_contract.md)
- The route checks request length and media type before CSRF can parse the form. A dedicated parser upload handler accepts one file in memory within 5 MiB, and a one-request permit bounds parsing and inference per process. Pillow verifies the actual container, single-frame status, full decode, EXIF orientation, dimensions and pixel budget. The guard is specific to recognition. Existing cover uploads keep their existing handlers.
- The selected MobileNetV3-Small artifact is 6,182,904 bytes with SHA-256 `7fd1bdc3ee6609160c148d9a246e408904696302ab012510f1d5e23fd42ae81b`. The source and local destination match. The engine pins the compact manifest and frozen class order, then loads the exact verified Safetensors bytes with matching keys, shapes and dtypes using `pretrained=False`. Weights and both venvs are ignored. [Manifest](../backend/recognition/artifacts/metadata.json) · [License and modification notice](recognition-provenance/NOTICE.md)
- The first eligible POST initializes a worker singleton. Initialization failures are cached until restart. Inference uses FP32, eval mode, disabled gradients, inference mode and two Torch CPU computation threads. The exact `plantpal_shared_224_v1` transform uses EXIF-corrected clean RGB, PIL bilinear resize to a short edge of 256 with antialiasing, centered 224 crop, TorchVision tensor conversion and ImageNet normalization. CPU is the default. Explicit MPS was verified with fallback disabled.
- Six class records resolve by unique slug and matching scientific name. Aloe vera, Chlorophytum comosum, Ficus lyrata and Crassula ovata have null mappings. The API tests checked all ten classes and verified null when an expected record is missing or its scientific name differs. Actual HTTP outputs included all six mapped classes and two unmapped classes. No care content was copied into inference. [Phase 9A species mapping](phase9a_species_mapping.csv)

## Runtime and rollout

Python 3.11.18 in `backend/.venv-recognition` on macOS 27.0 arm64. The separate hashed lock resolves 33 exact wheels from PyPI, including Torch 2.15.0, TorchVision 0.29.2, timm 1.0.31, Safetensors 0.8.0, NumPy 2.4.6 and NetworkX 3.6.1. Django 5.2.18, DRF 3.18.3, Pillow 13.0.0 and all baseline lock pins were preserved. The hash-enforced resolver replay succeeded. Native imports, JPEG/PNG/WebP Pillow support and strict model construction passed. [Wheel sources and hashes](../backend/requirements-recognition-lock-macos-arm64.txt)

```sh
PLANTPAL_RECOGNITION_ENABLED=true PLANTPAL_RECOGNITION_DEVICE=cpu pnpm dev:recognition
pnpm dev
```

Run the commands in separate terminals. The recognition launcher selects the separate environment and binds Django to port 8000 with no autoreloader. Stop with **Ctrl+C**. Restart with `PLANTPAL_RECOGNITION_ENABLED=false pnpm dev:backend` for rollback. This selects the original environment and restores the disabled capability and POST 404. The React Identify page remains the existing preview/manual-guide flow. [Setup and MPS startup](phase9b_runtime_setup.md)

## Model parity and service independence

The verification predeclared three generated images (RGBA PNG, EXIF-oriented JPEG and WebP) and the three previously designated validation assets for class indices 0, 3 and 8. Source images were read in place and verified against manifest hashes. The frozen independent test set was left out of the run. The Lab reference used its Phase 8 decoder and frozen evaluation transform with the same formal checkpoint loader. Reference tensors and scores were written outside the Lab.

| Device | Fixtures passed | Tensor max absolute difference | Max absolute delta across all ten scores | Top-three and repeat behavior |
| --- | ---: | ---: | ---: | --- |
| CPU | 6/6 | 0 | 0 | Order, scientific names and repeat scores identical |
| MPS | 6/6 | 0 | 0 | Order, scientific names and repeat scores identical |

The tolerance was `rtol=1e-5`, `atol=1e-6`, on the same device. An OS sandbox denied all network access and Lab file reads for the integrated parity process. The instrumented HTTP backend also denied reads from the Lab and connections to port 8766. The user's independent Lab process remained untouched. These checks exercised a PlantPal model backed only by its packaged metadata, labels and verified local checkpoint.

## Integrated localhost performance

Three existing validation inputs were cycled in a sequential CPU sample through the Vite proxy. The measured cold request was the first recognition in a fresh Django process after earlier native verification had populated OS caches. Timing covers multipart upload, inference, mapping and response transfer. The model initialization interval includes deferred ML imports, artifact verification, construction and load.

| Observation | Actual |
| --- | ---: |
| Initialization | 883.3 ms |
| First HTTP request | 945.17 ms |
| Warm median, 30 consecutive requests | 35.74 ms |
| Warm P95, nearest rank | 42.32 ms |
| Warm maximum | 44.06 ms |
| First and warm outcomes | 31 successes, 0 failures |
| Backend RSS before recognition / after first / after warm series | 55.59 / 418.25 / 471.83 MiB |

All measured requests fit the existing 15-second client timeout. The first native-import diagnostic in a separate restricted process took 12.95 s to initialize. Cold startup depends on host caches and load. The benchmark measures the local integration, with no production capacity or recognition accuracy estimate.

## Regression, HTTP and integrity checks

| Check | Result |
| --- | --- |
| Original backend, unchanged baseline environment | 30/30 original tests passed in the focused baseline run. Final disabled suite ran 52 tests with 51 passes and one expected skip for native parity. Capability returned false with Torch absent and no ML imports. |
| Recognition backend | All 52 tests passed in the separate environment, including the real CPU golden fixture. |
| System, lock and schema checks | Both Django system checks passed. `pip check` passed. The hash-enforced lock replay resolved. Migration drift check reported no changes. Frontend lint passed. |
| Actual HTTP | Vite-proxied enabled/disabled capability, anonymous and authenticated CSRF POSTs, missing/invalid CSRF, real ranked predictions, mapped/null IDs, malformed images, unsupported formats, file/pixel limits, multiple files, extra fields, busy 429 and cached unavailable 503 passed. The total body ceiling was checked directly against Django before application parsing. |
| Explicit MPS and rollback | A separate MPS POST through Vite passed against the MPS reference. Stopping it and launching the original environment with the flag disabled returned false and POST 404. |
| SQLite and storage | HTTP checks used a disposable schema materialized from Django models and temporary media/upload directories. Recognition left SQLite bytes and upload directories unchanged. The application DB and `.env` retained their source hashes. No new migration or live DB schema change occurred. |
| Workspace integrity | Before/after inventories matched across 10,188 entries in the baseline venv and 92,167 Lab files/directories outside Git metadata. The selected source checkpoint also retained its exact byte hash. User media state was unchanged. |

The application checks framing after WSGI has interpreted the request. Its middleware can prevent application parsing and inference after rejecting a length header. Django's development server and Vite still handle bytes at the transport layer. An eager oversized proxy request produced a 413 on Django and a reset during client upload. A follow-up direct HTTP check confirmed the bilingual 413 without sending the body. Framing validation, transport limits and timeouts remain ingress responsibilities before network deployment.

## Files and local evidence

| Area | Files |
| --- | --- |
| Recognition | `backend/recognition/__init__.py`, `engine.py`, `errors.py`, `images.py`, `middleware.py`, `species.py`, `views.py`, `artifacts/metadata.json`, `artifacts/species.json`, and `tests/{__init__.py,test_api.py,test_engine.py,parity_reference.json}` under that package |
| Backend, dependency and launch wiring | `backend/config/settings.py`, `backend/plants/urls.py`, `backend/.env.example`, `backend/requirements-recognition.txt`, `backend/requirements-recognition-lock-macos-arm64.txt`, `scripts/backend.cjs`, both `package.json` files and `.gitignore` |
| Documentation | Root and backend READMEs, `docs/recognition-provenance/`, and the four `docs/phase9b_*` deliverables. `.gitattributes` preserves the archived publisher HTML byte for byte. |

The ignored output directory is `/Users/qiweiliang/Documents/GitHub/plantpal/.verification/phase9b/`. The primary files are:

| Artifact | Exact local path |
| --- | --- |
| Parity results | `/Users/qiweiliang/Documents/GitHub/plantpal/.verification/phase9b/model_parity_results.csv` |
| Benchmark summary | `/Users/qiweiliang/Documents/GitHub/plantpal/.verification/phase9b/http_benchmark_summary.csv` |
| Captured API response | `/Users/qiweiliang/Documents/GitHub/plantpal/.verification/phase9b/example_recognition_response.json` |
| Integrated checks | `/Users/qiweiliang/Documents/GitHub/plantpal/.verification/phase9b/http-integration.log` and `.verification/phase9b/http-checks.json` |
| Test logs | `/Users/qiweiliang/Documents/GitHub/plantpal/.verification/phase9b/integrated-tests.log` and `.verification/phase9b/disabled-regression-tests.log` |
| Extra receipts | `.verification/phase9b/` contains raw timing, CPU/MPS parity, proxy and Django logs, wheel provenance, rollback and integrity checks. [Machine-readable verification index](phase9b_verification.json) |

The supported rollout is local macOS arm64 coursework use. Four guides remain unavailable, and the prototype has a ten-species vocabulary with uncalibrated scores. Browser interaction belongs to Phase 9C.
