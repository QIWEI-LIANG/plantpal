# Phase 9C browser verification

Date 2026-12-04, Asia/Shanghai. Actual Chromium 159.0.8154.6 ran on macOS arm64 using the existing Playwright 1.62.1 runtime. The desktop viewport was 1365 × 960, with an additional touch-enabled 390 × 844 viewport. The browser visited Vite at `127.0.0.1:5173`; Vite sent API requests to Django at port 8000. The enabled Django process used the provisioned CPU checkpoint and was denied access to the Lab directory and port 8766. Browser request logs recorded no external requests.

## Real browser and API checks

| Flow | Observed result |
| --- | --- |
| Guest opens Identify and checks capability | Real enabled GET succeeded. Recognition was disabled until a valid photo was decoded. |
| Preview and identify | The file appeared in the preview before any POST. An explicit click sent one CSRF-protected multipart file named `image`. The actual API returned three predictions. The page rendered those three in response order. |
| Explicit choice | All radios started unchecked and Confirm was disabled. Tab focused the first radio, Space selected it, and Confirm became enabled. Selecting alone did not fetch species details. |
| Mapped guest care | Confirming Monstera deliciosa fetched the actual species detail and opened the existing care modal with light and watering information and **Sign in to add a plant**. Escape closed the dialog. |
| Signed-in create | The guest My Plants route showed sign-in. After signing in with a disposable account, a second real recognition and confirmation opened the same care form. No plant POST occurred until the required location was filled and the existing form submitted. One 201 response created a Monstera pot and opened My Plants. The request omitted a cover. |
| Unmapped care | A genuine response contained Ficus lyrata with `species_id: null`. Confirm displayed the common and scientific names and the missing-guide message. No detail fetch or care/add button appeared. |
| None of these and Retake | Confirming None of these displayed the unidentified state and manual-guide action. The Retake button opened a native file chooser event. Canceling left the empty upload interface and focused the file input. |
| Invalid replacement | A wrong MIME type cleared the previous results and photo. Oversized and corrupt replacements gave controlled errors without posting. A valid 100 × 100 PNG reached the real API and displayed its minimum-size error. |
| English, Chinese and narrow screen | English interaction completed on desktop. At 390 px Chinese results used the verified local labels and opened the Chinese care modal. The panels stacked and document width stayed within the viewport. |
| Existing navigation | Plant Guides, sign-in and My Plants remained usable. The signed-in browser also navigated to Care Reminders, Community and My Friends, with their API reads succeeding. |
| Actual disabled fallback | Restarted the original backend environment with recognition disabled. The browser showed local preview and reached Plant Guides without sending a recognition POST. |

The fixture database was built in a disposable directory from the existing Django models. It ended with one disposable account, one explicitly submitted pot and the six seeded species. Media and temporary upload folders stayed empty, and cleanup removed the database. The test read two previously designated public validation photos, verified their hashes and left the frozen independent test images outside the run. This was a functional check, with no accuracy measurement or participant evaluation.

## Controlled failure and race checks

| Scenario | Browser result |
| --- | --- |
| Capability failed with a non-JSON 502 | Local preview and the manual-guide button stayed available. **Check recognition again** succeeded against the real backend. |
| Recognition POST returned 503, 429, 403 or 413 | Each mocked error displayed a controlled message and a retry path. |
| Connection reset | The page described the interrupted upload, offered retry and suggested a smaller photo if the issue persisted. Retry successfully called the real model. |
| Timeout | A held browser route and clock advance exercised the shared 15-second abort. The pending button stayed disabled and the timeout appeared as a recoverable error. |
| Guide lookup 404 or changed scientific identity | The confirmed Monstera choice stayed visible. The guide modal opened only when the retry returned the actual matching record. |
| Retake and navigation during a pending request | Chromium observed cancellation. Leaving Identify revoked the preview URL. A replaced photo's old preview URL was also revoked. |
| Late result after a replacement image | A delayed older response completed after the newer real recognition. The newer candidate list and unselected state stayed visible. |

## Screenshots and logs

The six PNGs were captured from guest views and inspected. They use public plant validation photos and show no private account details.

| Screenshot | Local path |
| --- | --- |
| Local photo preview | `.verification/phase9c/01-image-preview.png` |
| Three genuine suggestions | `.verification/phase9c/02-three-suggestions.png` |
| Confirmed matched care guide | `.verification/phase9c/03-confirmed-mapped-guide.png` |
| Confirmed unmapped species | `.verification/phase9c/04-unmapped-guide-unavailable.png` |
| Left unidentified | `.verification/phase9c/05-left-unidentified.png` |
| Chinese suggestions at 390 px | `.verification/phase9c/06-chinese-mobile-results.png` |

Screenshot photo credits from the frozen attribution record are Luis Parravicini for the Monstera photo and Lilibeth Mero for the ZZ plant photo. Both originals are CC BY 4.0. The screenshots show scaled previews of the originals. [Monstera source](https://www.inaturalist.org/photos/115926374) · [ZZ plant source](https://www.inaturalist.org/photos/124732372) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

The exact local evidence directory is `/Users/qiweiliang/Documents/GitHub/plantpal/.verification/phase9c/`. It contains `browser-enabled.json`, `browser-disabled.json`, their corresponding logs, `browser-runner.log`, Django and Vite logs, test logs, integrity results and the browser harness. The 390 px check used an emulated viewport on desktop Chromium. [Machine-readable verification index](phase9c_verification.json)
