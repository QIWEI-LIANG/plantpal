# Phase 9D PlantPal improvements

Date 2026-12-05, Asia/Shanghai. **Accepted for the local coursework prototype.** Branch `feature/local-plant-recognition` started from Phase 9C commit `6f0a67a4825f1081ad521a36a3a0b25119cfecc2`. The working copy already contained a user edit in `improve.md`, which was preserved.

## Catalog and database

PlantPal now has ten bilingual guides. The six original slugs and database IDs were preserved while their editorial names and care copy were revised. The four new stable slugs are below.

| Class | Scientific name | Stable slug | Catalog change |
| ---: | --- | --- | --- |
| 0 | Monstera deliciosa | `monstera` | Updated |
| 1 | Epipremnum aureum | `pothos` | Updated |
| 2 | Spathiphyllum wallisii | `peace` | Updated |
| 3 | Dracaena trifasciata | `snake` | Updated |
| 4 | Aloe vera | `aloe` | Added |
| 5 | Chlorophytum comosum | `spider` | Added |
| 6 | Ficus elastica | `rubber` | Updated |
| 7 | Ficus lyrata | `fiddle-leaf-fig` | Added |
| 8 | Zamioculcas zamiifolia | `zz` | Updated |
| 9 | Crassula ovata | `jade` | Added |

The existing JSON fields retain their bilingual values. `tip.zh` and `tip.en` hold the description. `tip.guide` adds soil, temperature, humidity, feeding, problems, safety and source records displayed in the existing care modal. Light, water and inspection advice remain in their existing fields. The detail view exposes safety before its expandable care and reference section. Existing reminders still schedule an inspection, with watering based on soil condition. No schema migration was needed. [Care guide references](phase9d_care_guide_sources.md)

The normal seed command is insert-only. The `update_plant_catalog` command makes a private SQLite backup first and updates only intended editorial fields for matching records. Scientific-name or slug conflicts roll back the catalog transaction. The disposable run created four and updated six, then created and updated zero on its second run. It preserved an unrelated guide and all 17 non-catalog tables, including test accounts, pots, care records, reminders, community data and access permissions.

The authorized update then created four and updated six in `backend/db.sqlite3`. Its backup is:

```text
/Users/qiweiliang/Documents/GitHub/plantpal/.verification/phase9d/backups/plantpal-before-phase9d-2026-12-05.sqlite3
```

Before/after comparison against the backup confirmed the six original primary keys and scientific identities, all **18** non-catalog tables and the existing schema were preserved. SQLite `quick_check` passed and `foreign_key_check` returned zero violations. Future updates use `pnpm backend update_plant_catalog --backup <new-local-file>`. [Setup and catalog commands](../README.md)

## Recognition labels and startup

Phase 9C used the database catalog to render Chinese labels. A missing mapping meant the page fell back to the frozen English model label. Phase 9D joins the verified vocabulary by fixed class index and scientific name to the source-controlled seed catalog. The API returns bilingual `name` alongside the existing `common_name` and resolves `species_id` separately from a matching live slug and scientific name. A missing or renamed row still produces a null ID and a translated name. Changing the interface language reads the alternate name from the current result without inference.

`pnpm dev:recognition` selects the recognition venv, enables CPU recognition and starts Django on `127.0.0.1:8000` without auto-reload. Run `pnpm dev` in a second terminal and open `http://127.0.0.1:5173/`. Existing process variables override the launcher defaults. Optional MPS uses `PYTORCH_ENABLE_MPS_FALLBACK=0 PLANTPAL_RECOGNITION_DEVICE=mps pnpm dev:recognition`. Manual-guide rollback uses `PLANTPAL_RECOGNITION_ENABLED=false pnpm dev:backend`.

The user's existing listeners occupied ports 8000 and 5173. Verification used `pnpm dev:recognition` with only the isolated port overridden to 18000 and an ignored Vite config on 15173. The launcher test verified the normal loopback port 8000, enabled CPU defaults, no autoreload and explicit overrides. The actual Django process confirmed MPS and disabled flags can override the defaults. Phase 9D browser inference used CPU. The MPS compatibility evidence remains the Phase 9B same-device test.

## Verification

| Check | Actual result |
| --- | --- |
| Frontend | ESLint and Vite production build passed. |
| Django | Both system checks passed. Enabled suite 55/55, disabled baseline 54 passed and one expected native-model skip. Schema drift check found no changes. |
| Launcher | Three Node tests passed. Django received explicit feature and device overrides. |
| Browser | Seven enabled scenarios and one disabled scenario passed in Chromium. The existing CPU model returned ZZ plant, Rubber plant and Fiddle-leaf fig. Chinese rendered 金钱树、橡皮树、琴叶榕. Switching to English reused the single recognition response. |
| Guide flow | All ten guides opened in both languages. A real result with a deliberately mismatched disposable catalog row retained the Chinese name and a null ID. A separate mocked lookup failure retained the translated confirmed choice. A signed-in user submitted an explicit Ficus lyrata pot through the existing form. None of these, Retake and manual fallback passed. |
| Isolation and integrity | Browser-only writes used a disposable database and media paths. It contained one fixture account, one explicitly created pot and ten guides before cleanup. There were no retained uploads. The enabled Django process was denied Lab file access and access to its service port. The approved checkpoint still hashes to `7fd1bdc3ee6609160c148d9a246e408904696302ab012510f1d5e23fd42ae81b`. |

Evidence is under `.verification/phase9d/`, including the browser and regression logs, both SQLite comparison receipts, the protected backup and these screenshots:

- `01-chinese-recognition.png`
- `02-english-recognition.png`
- `03-new-jade-care-guide.png`
- `04-updated-guide-catalog.png`
- `05-confirmed-fiddle-leaf-guide.png`

The source changes cover the catalog data and management commands, the recognition species resolver, the Identify page, the care modal and its styles, both package manifests, the backend launcher, regression tests, startup READMEs and this phase's records. [Complete file and evidence list](phase9d_verification.json)

The coursework classifier still supports ten classes and produces uncalibrated suggestions. The browser work verifies functionality with public validation inputs and disposable accounts. Formal user evaluation lies outside Phase 9D.
