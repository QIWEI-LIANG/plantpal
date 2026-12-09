# Phase 9A application audit

Audit date 2026-12-04, Asia/Shanghai. Scope covers the existing application, its local baseline and preparation for integrating the accepted ten-species model.

## Repository and baseline

| Item | Observed |
| --- | --- |
| Physical working directory and Git root | `/Users/qiweiliang/Documents/GitHub/plantpal` |
| Origin fetch and push | `https://github.com/QIWEI-LIANG/plantpal.git` |
| Initial branch and status | `main`, clean, tracking the local `origin/main` reference |
| Baseline HEAD | `6144e78750f05fff84c9cfbd7d9296594d526478` (`mac update`) |
| Work branch | Created local `feature/local-plant-recognition` at baseline HEAD after verifying it was absent |
| Instructions | Checked repository and ancestor paths for `AGENTS.md`. The application has no applicable file. The Lab has its own `AGENTS.md` and was inspected under the explicit read-only authorization. |
| Local state | Ignored dependencies, environment configuration, media and SQLite data are outside the tracked baseline. The Git branch and four preparation documents are the Phase 9A deliverables. |

## Application structure

| Area | Entry points and responsibilities |
| --- | --- |
| Frontend | `plant-nursery/src/main.jsx` mounts React 19.3.0 with StrictMode. `App.jsx` and `components/AppLayout.jsx` manage state-based navigation and shared modals. `pages/`, `components/`, `hooks/`, `data/` and `styles/` contain the UI. The service boundary is `src/services/api.js`. |
| Tooling and routing | pnpm 12.9.1, root and frontend `package.json` and `pnpm-lock.yaml`. Vite 8.3.2 builds into `plant-nursery/dist/`. `plant-nursery/vite.config.js` binds strictly to `127.0.0.1:5173` in development and port 4173 in preview. Both proxy `/api` to `127.0.0.1:8000`. |
| Backend | `backend/manage.py` loads `config/settings.py`. `config/urls.py` mounts Django Admin, `accounts`, `plants` and `community`. `config/wsgi.py` exposes WSGI. DRF serializes data and applies permissions, pagination and bilingual error handling. |
| Runtime | Apple Silicon macOS (`Darwin arm64`), Node 26.13.1, Python 3.11.18 in `backend/.venv`, and a separate `.tools/uv` tooling environment with managed Python. `scripts/backend.cjs` chooses the venv executable for macOS or Windows. Node dependencies are installed in both package directories. |
| Python dependencies | `.python-version` targets 3.11. `backend/requirements.txt` pins Django 5.2.18, DRF 3.18.3, python-dotenv 1.2.4 and Pillow 13.0.0. `backend/requirements-lock.txt` adds asgiref 3.12.1, sqlparse 0.6.0 and tzdata 2026.5. |
| Startup | Root terminals run `pnpm dev:backend` (Django on `127.0.0.1:8000`) and `pnpm dev` (Vite). `pnpm build` and `pnpm preview` serve the built frontend for local checks. `pnpm setup:macos` and `pnpm init:backend` are initialization commands that can install dependencies, migrate and seed. |
| Deployment | The repository defines local Vite/Django startup, Windows venv selection, WSGI and static/media roots. There is no checked-in production container, process supervisor, reverse-proxy configuration, CI deployment workflow or ASGI entry point. The same-origin proxy and loopback binding are local development settings. |

`backend/.env` is loaded with process variables taking precedence. The actual configuration supplied all five expected keys. `DJANGO_SECRET_KEY` is required. `DJANGO_DEBUG` defaults to false and controls Secure cookies. `DJANGO_ALLOWED_HOSTS` defaults to loopback names. `DJANGO_CSRF_TRUSTED_ORIGINS` takes a comma-separated list. The example lists the local Vite development and preview origins. `DJANGO_DB_NAME` selects SQLite, with relative names resolved under `backend/`. Frontend requests use relative URLs and require no frontend environment file.

## API and access control

Paths below are under `/api/` and use trailing slashes. `/admin/` uses Django staff permissions.

| Area | Methods and paths |
| --- | --- |
| Accounts | GET `auth/csrf/`, POST `auth/register/`, `auth/login/`, `auth/logout/`, GET/PATCH `auth/me/` |
| Species | GET `species/` with `search`, `category`, `page` and `page_size`. GET `species/<int:pk>/`. |
| Pots | GET/POST `plants/`, GET/PATCH/DELETE `plants/<uuid:pk>/`, GET `plants/<uuid:pk>/cover/` |
| Care | POST `plants/<uuid:pk>/care/`, GET `care-logs/` and `dashboard/` |
| Plant access | GET/POST `plants/<uuid:pk>/access/`, DELETE `plants/<uuid:pk>/access/<int:access_id>/` |
| Community | GET `users/`, GET/POST `friendships/`, PATCH `friendships/<int:pk>/`, GET/POST `posts/`, DELETE `posts/<int:pk>/`, PUT/DELETE `posts/<int:pk>/like/`, GET/POST `notifications/`, PATCH `notifications/<int:pk>/`, POST `feedback/` |

- `accounts/authentication.py` uses Django sessions and enforces CSRF on every unsafe request, including anonymous POSTs. CSRF bootstrap, login, registration and species reads have `AllowAny`. The remaining API uses `IsAuthenticated` by default. The login and registration views share the configured `auth` throttle at 30/minute. Registration checks password confirmation and logs in the new user.
- `services/api.js` fetches `/auth/csrf/` when an unsafe request needs a CSRF cookie. It sends `X-CSRFToken` and same-origin cookies, supports JSON and browser-generated multipart, accepts an abort signal and times out a fetch after 15 seconds. The HttpOnly session cookie and readable CSRF cookie are SameSite=Lax and Secure outside DEBUG. No CORS middleware is configured. `config/errors.py` provides the DRF error envelope `{error:{code,message:{zh,en},fields}}`.
- `plants/permissions.py` scopes reads to owners and active per-pot caretakers. Owners alone edit or delete pots and manage access. Friendship enables granting access and sending reminders, with the grant checked on each relevant plant request. Community views scope edits and reads by author, participant or recipient as appropriate.

## Database and care data

The configured local file is `backend/db.sqlite3` (SQLite 3.53.1 in the venv). Settings use a 20-second SQLite timeout and IMMEDIATE transactions. The audit queried schema, applied migration names and shared species using a SQLite `mode=ro` connection. All four application migrations on disk appear in the applied ledger (`accounts.0001`, `community.0001`, `plants.0001` and `plants.0002`). The baseline commands below used an isolated in-memory test or inspection database where they needed a database.

| App | Business tables and relationships |
| --- | --- |
| Accounts | `accounts_user` is the custom Django user model. Django maintains permission and session tables. |
| Plants | `plants_plantspecies` is shared reference data. `plants_userplant` has an independent UUID per pot, owner FK and protected species FK. `plants_plantaccess` stores a unique caretaker grant per pot. `plants_carelog` links a pot and actor and constrains allowed observations/outcomes. Covers are authorized files under `backend/media/plant-covers/`. |
| Community | `community_friendship`, `community_post`, `community_like`, `community_notification` and `community_feedback` hold friendship, forum, like, reminder and feedback state. |

`PlantSpecies` has a unique slug and a scientific-name field. It stores bilingual names, difficulty, light, water, check guidance and tips, with art and category fields. The numeric primary key is local to each database. The six local species agree with `backend/plants/seed_data.json`. Their English and Chinese light, water, check guidance and tips are populated. [Frozen class comparison](phase9a_species_mapping.csv)

## Current recognition workflow

1. `AppLayout.jsx` and links in `HomePage.jsx` and `GuidesPage.jsx` open the public `identify` page through `App.jsx`. `pages/IdentifyPage.jsx` uses the existing `PageHeading`, `Icon` and the upload/result layout in `styles/app.css`.
2. The file input selects one JPEG, PNG or WebP. It checks declared MIME and a 5 MiB ceiling, stores the name and creates a local object URL that is revoked on change/unmount. An invalid selection shows a bilingual alert and resets the file input. A prior valid preview can remain after invalid reselection in the baseline.
3. The recognition button is disabled. The right pane displays a manual guide link. There is no recognition client, request, backend route, provider, mock result, pending inference state or success state. The existing error state applies to file selection only.
4. The manual link opens `GuidesPage.jsx`, which queries the public paginated `GET /api/species/?search=...&category=...` using `useApiResource` and `apiList`. Search covers bilingual names and scientific names. List JSON is `{count,next,previous,results}`. Each species includes `id,slug,name,scientific,type,color,difficulty,light,water,check,tip,beginner,drought_tolerant`. `GET /api/species/<id>/` returns the same record shape. `App.jsx` opens `SpeciesDetails.jsx` via `onSpecies`; that modal renders the care fields.
5. Signed-in users submit `PlantForm.jsx` from the modal to `POST /api/plants/`. The JSON contract requires numeric `species`, `nickname` and `location`, with optional `owner_notes` and `next_check_at`. Multipart supports an optional `cover`. `PlantListView` and `PlantWriteSerializer` validate the species and assign the authenticated owner. The 201 response returns the new pot UUID, nested species, owner, pot and schedule fields, cover URL and access/check state. On success the app opens My Plants and refreshes data. Guests are directed to sign in from the modal. The upload for a pot cover is independent of recognition.

## Baseline verification

| Command or inspection | Actual outcome |
| --- | --- |
| `pnpm lint` | Exit 0. ESLint passed. |
| `pnpm build` | Exit 0. Vite 8.3.2 transformed 53 modules and produced a local build in 110 ms. |
| `pnpm check:backend` | Exit 0. No issues, zero silenced. |
| `DJANGO_DB_NAME=:memory: pnpm test:backend` | Exit 0. All 30 tests passed in 1.230 s using Django's isolated in-memory SQLite test database. Cover tests isolate media in temporary directories. |
| `makemigrations --check --dry-run` | Exit 0, no changes detected. Invoked with Django's connection name explicitly overridden to `:memory:` in-process before setup. |
| Read-only applied migration ledger | All checked-in application migration names present. |
| `backend/.venv/bin/python -m pip check` | Exit 0. No broken requirements. |

The Django suite in `backend/accounts/tests.py`, `backend/plants/tests/` and `backend/community/tests.py` covers CSRF/auth, owner and caretaker access, guides, seed idempotency, cover validation, scheduling, care and community flows. The frontend manifests expose lint and build checks and have no automated UI test script. Phase 9A baseline evidence is static inspection, automated checks and the read-only database query. The later plan specifies integrated HTTP, model parity and browser verification.

Phase 9A acceptance is **passed for preparation**. The [migration plan](phase9a_migration_plan.md) and [dependency assessment](phase9a_dependency_compatibility.md) record the decisions and verification still required before enabling local recognition.
