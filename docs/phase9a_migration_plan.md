# Phase 9A local recognition migration plan

The proposed integration runs the accepted MobileNetV3-Small checkpoint inside PlantPal's Django process. The public Identify page keeps its preview and manual guide path. A feature flag controls local inference, with CPU as the default. An account remains required to add a pot. Phase 9B implements the backend and Phase 9C connects the existing React page.

## Artifact verification

The source is `/Users/qiweiliang/Projects/PlantPal-Recognition-Lab`. The review used its Phase 8 implementation, contract and integration plan, Phase 7 prediction policy, Phase 5B weight acquisition report, `requirements-phase8.txt`, inference modules and artifact records. Files in that workspace were read in place.

| Field | Verified value |
| --- | --- |
| Publisher model and architecture | `timm/mobilenetv3_small_100.lamb_in1k`, `mobilenetv3_small_100` |
| Artifact | `outputs/phase5c/mobilenet_v3_small/best_model.safetensors`, formal kind `phase5c-formal-inference-v1` |
| File size | 6,182,904 bytes |
| SHA-256 | `7fd1bdc3ee6609160c148d9a246e408904696302ab012510f1d5e23fd42ae81b` |
| Version | `plantpal-indoor10-v0.1.0-phase5c-stage2-epoch5-7fd1bdc3ee66` |
| Selection | Stage 2, epoch 5 (global epoch 13), selected on validation. The saved model uses float32. |
| Safetensors header | 244 tensor entries with contiguous offsets spanning the payload. Classifier weight shape `[10,1024]` and bias shape `[10]`. |
| Sidecar | `best_model.json` matches `best_checkpoint_metadata.json` byte for byte. SHA-256 `16e2c749cba266e1c8df2d75888b93674ba87405a2d3953444684368da8c9592` matches the Phase 6 pre-evaluation record. |
| Frozen class order | `data/PlantPal-Indoor-10/curated/V0.1.0/class_to_idx.json`, SHA-256 `c016fbe0def6f364eb1e716a64f00904e84ecccad6eff75d3dc422302af2c3b5`. Exact agreement with the sidecar, `configs/target_species.yaml` and the ten indexed `service/species.json` rows. |
| Provenance and configuration | Verified frozen dataset-version, class-file, preprocessing configuration and training configuration digests against the sidecar and frozen provenance. The standalone API pins the same checkpoint size/hash and profile. |

The read-only checks established file and metadata identity. Actual tensor loading and score parity in a PlantPal process are Phase 9B acceptance checks. The Lab's Phase 8 evidence reported 6/6 same-device parity checks on CPU and 6/6 on MPS against its reference pipeline.

### Exact preprocessing

Keep `plantpal_shared_224_v1` from `service/images.py` and `src/datasets.py:image_transform('validation', ...)`. Verify and fully decode a single allowed image, apply EXIF transpose, convert to clean RGB, then use the same TorchVision PIL bilinear shorter-edge resize to 256, center crop to 224 × 224, `ToTensor()` with channel-first scaling, and normalization with mean `(0.485, 0.456, 0.406)` and standard deviation `(0.229, 0.224, 0.225)`. Inference receives `[1,3,224,224]` float32. Use the evaluation path with the same resize antialias behavior. The original publisher config uses bicubic preprocessing for its 1,000-class initializer. The fine-tuned model uses the frozen PlantPal profile.

### License and attribution

The Lab's archived publisher model card declares Apache-2.0. Its versioned timm table explicitly applies that license to this weight variant. The publisher revision is `76b303ec28c466e9df37f4745dfb7aef20ab87ae`, and the acquired initializer's recorded SHA-256 is `46d2c063b18125884c48937afa4c49e18128869e52e8db96df48bf0a4d7ff697`. The acquisition record's five evidence-file digests were verified in place. [Publisher weight table](https://huggingface.co/docs/timm/v1.0.31/models/mobilenetv3#pretrained-weights) · [Pinned publisher card](https://huggingface.co/timm/mobilenetv3_small_100.lamb_in1k/blob/76b303ec28c466e9df37f4745dfb7aef20ab87ae/README.md)

For local coursework, retain the Apache-2.0 text, publisher notices and citations to MobileNetV3, the LAMB/ResNet Strikes Back training recipe and timm as recorded in the card. Record the ten-class PlantPal fine-tuning and preserve the applicable training-data provenance and terms separately from the initializer license. Apache-2.0 distribution duties include accompanying license text, change notices, retained applicable attribution and any upstream NOTICE obligations. The Phase 5B approval covers local educational use. Publication or redistribution of the fine-tuned weights requires a separate rights and dataset-terms review. [Apache License 2.0](https://www.apache.org/licenses/LICENSE-2.0)

## Self-contained package

| Destination | Contents and source |
| --- | --- |
| `backend/recognition/artifacts/best_model.safetensors` | Local ignored Phase 5C checkpoint above. Provision separately in 9B and verify exact bytes and SHA-256 before enabling. |
| `backend/recognition/artifacts/metadata.json` | Compact runtime manifest derived from the verified sidecar and `configs/phase8_api.yaml`. Include kind, publisher ID, architecture, artifact version, size/hash, selected stage/epoch, precision, profile and parameters, initializer provenance and source-sidecar, frozen class/dataset version and training config digests. Store the digest of the packaged labels. Research paths and manifest data are unnecessary at runtime. |
| `backend/recognition/artifacts/species.json` | Exact index, scientific name, English common name and label-source records from `service/species.json`. This is the runtime class mapping. App-specific care slugs live in `species.py`. |
| `backend/recognition/engine.py` | Extract the required engine, strict checkpoint loading, preprocessing and ranking behavior described below. |
| `backend/recognition/images.py`, `middleware.py`, `views.py` | Reuse the decoder behavior and adapt request limits and response handling to PlantPal. The model accepts image bytes and returns suggestions independently of HTTP and SQLite. |
| `docs/recognition-provenance/` | From `models/phase5b/mobilenetv3_small_100.lamb_in1k/` retain `Apache-2.0.txt`, `README.md` (publisher card), `config.json`, `publisher_metadata.json`, `weight_license_evidence.html` and `acquisition.json` together so their recorded checksums remain verifiable. Add `NOTICE.md` with the derivative's changes, credits and provenance. |
| `backend/recognition/tests/` | Django integration and model/parity tests distilled from `tests/test_recognition_api.py`, `tests/test_recognition_service.py` and the Lab's Phase 8 parity procedure. Use generated fixtures and a compact reference receipt. |

Lab import edges and their Phase 9B replacement:

| Lab dependency | Keep in PlantPal | Lab dependencies avoided |
| --- | --- | --- |
| `service/recognition.py` → `service/config.py`, `service/runtime.py` | Package-relative JSON, Django feature settings, engine singleton and explicit device. Use a local file and `pretrained=False`. | Lab root, YAML config at runtime, Lab caches, global socket monkey-patching, launcher, service WSGI, standalone frontend and settings. PyYAML remains a dependency of timm. |
| `service/recognition.py` → `src/evaluation.py:verify_checkpoint` | Compact identity checks with `pathlib`, `hashlib` and JSON. Pin the approved checkpoint digest in code, check the manifest and exact label order/digest, and verify installed files at initialization. | Evaluation imports `src/metrics.py` (scikit-learn), `src/paired_statistics.py` (NumPy), `src/datasets.py`, `src/plant_data.py` and `src/models/model_factory.py`. The frozen manifest and configuration digests are provenance evidence, independent of runtime file access to the Lab. |
| `src/formal_checkpoints.py:inference_load,strict_state` → `src/models/timm_adapter.py:construct,file_digest` | `timm.create_model('mobilenetv3_small_100', pretrained=False, num_classes=10)`, `safetensors.torch.load_file(..., device='cpu')`, strict keys/shapes, transfer to chosen device as float32 and disable gradients. | Model factory, `src/models/training_modes.py`, ResNet18, weight initializer loads, optimizers, RNG capture and resume/pickle checkpoint helpers. |
| `src/datasets.py:image_transform` → TorchVision and `src/plant_data.py` | Only the deterministic validation transform and constants. | Training augmentation, manifest datasets, DataLoaders and source/acquisition helpers. |
| `service/images.py` → Pillow and `service/errors.py` | Decode and validate in memory with structured recognition errors translated to PlantPal's envelope. | Research image loaders and the stored-pot cover pipeline. |
| `top_three` → NumPy | Validate ten finite softmax entries in [0,1], sum within `1e-6`, then use stable ordering by descending score and ascending class index. The standard library can implement ranking. | Direct NumPy use in ranking. TorchVision still requires NumPy as a distribution dependency. |

The package excludes training datasets and manifests, acquired photos, review databases, training/evaluation tools, experiment outputs, ResNet18 and initializer weights, optimizer/resume artifacts, research environments and unrelated dependencies.

## Phase 9B backend design

1. Add `GET /api/recognition/` for `{enabled: boolean}`. The capability response is public and does no model initialization. Add `POST /api/recognition/` for suggestion-only requests. Default `PLANTPAL_RECOGNITION_ENABLED` to false and `PLANTPAL_RECOGNITION_DEVICE` to `cpu`. Allow public recognition within the local deployment and preserve the application's session and CSRF implementation, including anonymous CSRF enforcement. Continue using the existing private pot-creation endpoint after confirmation.
2. The POST accepts one `multipart/form-data` file named `image` and the existing `X-CSRFToken` header. Adopt the current Identify limit of 5 MiB and at most 64 KiB of multipart framing (5,308,416 total bytes). Keep single-frame JPEG/PNG/WebP, 16,000,000 decoded pixels and a 224-pixel minimum oriented edge. Inspect actual decoded content, enforce limits before allocating decoded pixels and reject empty, malformed, truncated or animated input. Require a finite request length in the local serving profile and one file with no extra form fields.
3. Attach a recognition-only middleware before CSRF parsing. For the POST, reject disabled requests at the route boundary, enforce request bounds, limit parsing/inference to one in-flight request per process and set a capped in-memory upload handler before form parsing. Django's default memory handler can fall through above its memory threshold, so use an explicit bounded handler on this route. Cap accumulated bytes and part counts, reject disk-backed uploads and release the permit on every return or exception. Trusted HTTP ingress must enforce body framing, total size and read timeouts at transport level where WSGI cannot observe duplicate framing headers. Keep the application's existing limits for cover uploads and other forms.
4. Load and verify lazily once per worker under a lock after the feature is enabled. Cache a failed initialization as unavailable until restart and log sanitized diagnostics with a request ID. Import ML libraries only inside the recognition initialization path. Use CPU float32, `eval()`, disabled gradients and `torch.inference_mode()`. Start with one worker and two Torch CPU threads for the local profile, configured once per process. Select MPS only explicitly, check availability and fail clearly if the selected device or an operator is unavailable. The Torch fallback environment is process-wide and must be configured before import. The model can load entirely from the installed environment and local Safetensors file.
5. POST returns a request ID, artifact ID/version/hash, device, vocabulary size 10, `score_kind: "uncalibrated_softmax"`, `recognition_status: "suggestions_only"`, `user_confirmation_required: true`, `confirmed_species: null` and exactly three predictions. Each prediction contains `rank`, `class_index`, `scientific_name`, `common_name`, `model_score` and `species_id` (database PK or null). Use bilingual `{error:{code,message:{zh,en},fields}}` errors. Key statuses are 400 for invalid input, 403 for CSRF, 404 for disabled POST, 411 for missing length, 413 for byte/pixel limits, 415 for unsupported media, 429 for busy (with `Retry-After`), and 503 for initialization/inference failure. Add `Cache-Control: no-store` on recognition responses. Avoid retaining uploads, original filenames, EXIF or confirmation history.
6. Query current `PlantSpecies` rows by the verified unique slugs in the CSV, and require that a record's scientific name matches the explicit mapping before returning its PK. IDs shown in the CSV are observations from this database. Use current records in each installation and return null on missing or mismatched rows. The six exact records can use their existing care fields and pot FK. Aloe vera, Chlorophytum comosum, Ficus lyrata and Crassula ovata remain selectable model suggestions without guide or add actions. Kew documents `Sansevieria trifasciata` as a synonym of the supported `Dracaena trifasciata`. The current database and seed already use the accepted name, so the resolver needs no synonym redirect. [Kew Plants of the World Online](https://powo.science.kew.org/taxon/77164235-1)

### Proposed Phase 9B files

| File | Change |
| --- | --- |
| `backend/config/settings.py`, `backend/.env.example` | Wire feature/device settings and route-specific middleware. Document defaults. |
| `backend/plants/urls.py` | Register the recognition path using the existing `/api/` include. |
| `backend/recognition/__init__.py`, `engine.py`, `images.py`, `middleware.py`, `views.py`, `species.py` (all under `backend/recognition/`) | Add the package, strict loader/model lifecycle, bounded decoder, request guard, DRF view and verified slug resolver. |
| `backend/recognition/artifacts/metadata.json`, `species.json`, `best_model.safetensors` (all under `backend/recognition/artifacts/`) | Package the verified manifest and labels and provision the local ignored checkpoint. |
| `backend/recognition/tests/__init__.py`, `test_api.py`, `test_engine.py`, `parity_reference.json` (all under `backend/recognition/tests/`) | Cover API and engine behavior and capture the deterministic reference. |
| `package.json`, `plant-nursery/package.json` | Include `recognition` in each `test:backend` script so tests run through existing entry points. |
| `backend/requirements-recognition.txt`, `backend/requirements-recognition-lock-macos-arm64.txt` | Add separate inference requirements and a resolved first-target lock. |
| `.gitignore`, `README.md`, `backend/README.md`, `docs/recognition-provenance/` | Ignore the local weight path and document provisioning, settings, checks and license evidence. |

This package needs no model registration in `INSTALLED_APPS`, schema migration or seed edit. Existing plant, guide, care and account handlers already provide the required behavior.

## Phase 9C frontend design

- Keep the Identify navigation entry, bilingual visual design, panels and manual guide link. When the capability check reports disabled or the endpoint is unavailable, fall back to local preview and manual guides. Retain file/name and the preview URL in component state. A fresh selection, invalid replacement, Retake or unmount cancels requests and clears stale results, selection and confirmation. Revoke object URLs when replaced or on unmount.
- Start recognition only after a user action. Send `FormData` through the shared relative API helper with its abort signal, CSRF and 15-second timeout. Disable duplicate submissions while pending. Show inline progress, controlled bilingual errors and a retry path. If a request has already been replaced, discard its response even when cancellation arrives late.
- Show three supported suggestions in model rank order, with scientific and common names. Use a keyboard-accessible radio group with no checked option initially and a disabled Confirm button until an option is selected. Omit numeric scores from the page. Explain the ten-species scope. A valid unsupported image can receive three suggestions. Leave threshold-based decisions out of the flow.
- On Confirm, record the user's choice in page state. For a verified `species_id`, fetch `/api/species/<id>/`, validate the returned record against the suggestion and use the existing `onSpecies` callback to open the care and add modal. If the lookup fails or changed, keep the selection visible with a guide-unavailable message and retry/manual guide path. Pot creation still requires explicitly submitting the existing PlantForm. Unmapped suggestions show the confirmed label and that no PlantPal guide is available. The recognition photo stays independent of the optional pot cover.
- **None of these** sets an unidentified state and offers manual guides or Retake. **Retake photo** also clears the selected file, preview and result and reopens the native picker from the user action. Preserve a usable upload control if the picker is canceled. Use accessible status/alert regions and focus transitions for upload, result and confirmation. Existing session changes remount the workspace, so a guest can read a matched guide before signing in and will start a new Identify session after sign-in.

| Phase 9C file | Change |
| --- | --- |
| `plant-nursery/src/pages/IdentifyPage.jsx` | Add capability, upload/request state, suggestion selection and confirmation. Consume the existing `onSpecies` prop from `App.jsx`. |
| `plant-nursery/src/services/api.js` | Export thin capability and recognition calls using the existing `api()` helper and a single `image` FormData field. |
| `plant-nursery/src/styles/app.css` | Add scoped result, selection and progress styles using existing panel, button and responsive conventions. |
| `plant-nursery/README.md`, `README.md` | Record the browser verification steps and update current feature and fallback instructions. |

## Acceptance gates and rollback

- In 9B, resolve the first-target dependency lock and run `pip check`, Django checks, all existing tests and recognition tests. Exercise real HTTP through Vite for anonymous/signed-in CSRF, disabled mode, invalid/oversized/duplicate uploads, busy and unavailable responses. Verify no disk uploads or recognition data writes. Exercise real 10-class inference on clean generated and EXIF-oriented inputs against a frozen same-device Lab reference, produced in a read-only Lab run with outputs outside the Lab. Compare tensor transformation, top-three order, scores (`rtol=1e-5`, `atol=1e-6`), names, artifact identity and repeatability. Measure cold and warm request time including the 15-second browser timeout budget. Confirm the app runs with the Lab directory and service unavailable.
- In 9C, run lint/build and browser checks for a clean guest flow, matched and unmapped selections, explicit confirmation, pot-form submission with a disposable test database, invalid file, service error/retry, None of these, Retake, stale responses, manual guide fallback, narrow layout and keyboard navigation. Confirm the existing guide, sign-in and pot flows continue to work.
- Disable `PLANTPAL_RECOGNITION_ENABLED` and restart Django to return to preview and manual guides. If code rollback is needed, revert the future integration commits and rebuild the frontend with the baseline package lockfiles. Remove the optional inference environment and local artifact only after rollback is verified. This plan needs no data rollback. Pots users choose to create remain ordinary existing-app records.
- Pending engineering checks are the Python 3.11 wheel lock and integrated parity, actual HTTP limits, latency and browser flow. The four missing guide records limit care linkage. Future coverage of those records requires sourced editorial content and separate authorization. Integrated runtime support beyond the first Apple Silicon target, release serving and weight distribution each require their own evidence. [Dependency assessment](phase9a_dependency_compatibility.md)
