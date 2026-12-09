# Phase 9C frontend recognition integration

Date 2026-12-04, Asia/Shanghai. **Accepted for the local coursework prototype.** Work started from the accepted Phase 9B checkpoint `cdbb4a1a2c95653088f8c55f8ee489daa4ff08f6` on `feature/local-plant-recognition`. The original application baseline is `6144e78750f05fff84c9cfbd7d9296594d526478`.

## Recognition and care flow

The existing Identify page checks capability on entry. While checking, the page shows a status message and keeps the recognition button disabled. A disabled or unavailable backend leaves preview and manual guide browsing available. A failed capability request offers a recheck.

The file input accepts one JPEG, PNG or WebP of up to 5 MiB. Browser decoding must succeed before the user can submit. Selection creates a local preview, and only **Recognize plant** sends the image. The upload and result panels retain the existing PlantPal layout. The page adds bilingual photography guidance and describes the ten-species scope.

The API client uses the shared same-origin helper, trailing-slash recognition routes, one `image` part in a browser-generated multipart body, the existing session and CSRF bootstrap, an abort signal and the 15-second timeout. The page prevents duplicate submissions and provides bilingual feedback for busy, unavailable, invalid-image, CSRF, timeout and network errors. A reset or timeout suggests retrying or using a smaller image. A new photo, invalid replacement, Retake and navigation clear the earlier result and cancel active work. The canceled request cannot update state even if its transport delivers a late reply. Preview blob URLs are revoked on replacement and unmount.

The page displays the three genuine suggestions in response order with accessible radios and no initial selection. It displays the common and scientific names and uses the existing PlantPal Chinese label if the current catalog record matches both the species ID and scientific name. Scores stay in the API response. Confirming **None of these** leaves the plant unidentified. **Retake photo** clears the state and opens the native picker. Canceling the picker leaves normal upload available.

For a confirmed mapped suggestion, the page fetches `/api/species/{id}/` and verifies its ID and scientific name. The existing `App.jsx` callback then opens `SpeciesDetails`. Guests can read the guide. A signed-in user must separately submit the existing `PlantForm` to create a pot. The recognition image never populates its cover field. A failed or mismatched lookup preserves the confirmed choice and offers a guide retry. Confirming a null mapping retains the chosen name and shows a guide-unavailable message.

The model still returns ten possible classes. The verified mappings are Monstera deliciosa, Epipremnum aureum, Spathiphyllum wallisii, Dracaena trifasciata, Ficus elastica and Zamioculcas zamiifolia. Aloe vera, Chlorophytum comosum, Ficus lyrata and Crassula ovata have null guide mappings. [Phase 9A species mapping](phase9a_species_mapping.csv)

## Files

| File | Change |
| --- | --- |
| `plant-nursery/src/pages/IdentifyPage.jsx` | Capability check, preview lifecycle, request and error state, accessible selection, confirmation and verified handoff to the existing care modal. |
| `plant-nursery/src/services/api.js` | Thin capability and multipart recognition calls through the shared API helper. |
| `plant-nursery/src/styles/app.css` | Scoped recognition layout, candidate controls, focus and status styles. |
| `README.md`, `plant-nursery/README.md` | Enabled launch command and current Identify instructions. |
| `.gitignore`, `docs/phase9c_*` | Ignore local evidence and document integration, browser verification and operation. |

The existing App, guide modal and form already expose the necessary callbacks. Phase 9C required no backend contract change or new dependency.

## Verification and rollback

The real CPU model ran through Django and Vite with the Lab directory and port 8766 inaccessible to the Django process. Chromium exercised the complete guest and signed-in flows, the unmapped result, None of these, Retake, file errors, both languages and a 390 px viewport. Controlled error, timeout, mismatched guide and late-response checks used browser interception alongside real-model retries. Screenshots and machine-readable evidence are under `.verification/phase9c/`. [Browser verification](phase9c_browser_verification.md) · [Verification record](phase9c_verification.json)

Frontend lint and production build passed. Both Django checks passed. The enabled suite passed 52/52. The original disabled environment passed 51 tests and skipped the optional native-model test. The disposable browser database contained one explicitly submitted Monstera pot, six existing seed species and zero uploaded files or covers. The real SQLite file and schema, original environment, model files, dependency locks and Lab inventory matched their pre-test evidence.

To roll back recognition, stop the enabled Django process and run `PLANTPAL_RECOGNITION_ENABLED=false pnpm dev:backend`. The original backend served the disabled capability and the browser continued to preview photos and browse manual guides. This ran on the local coursework configuration. The ten-species vocabulary and the existing guide coverage define the feature's scope. [User guide and startup](phase9c_user_guide.md)
