# Phase 9B recognition API

`/api/recognition/` is part of the existing PlantPal DRF API. Use the trailing slash and the same origin as the rest of the application. Local examples use Vite on `127.0.0.1:5173` and Django on port 8000.

| Method | Request | Success |
| --- | --- | --- |
| GET | No body. Guest and signed-in requests are allowed. | 200 with `{"enabled":true}` or `{"enabled":false}`. This reports configuration without importing or starting the model. An enabled worker can still return 503 on inference. |
| POST | Same-origin `multipart/form-data` with exactly one file field named `image` and the app's CSRF cookie/token pair. Send the token in `X-CSRFToken`. | 200 with three hypothesis suggestions. This endpoint has no confirmation or write action. |

Use `GET /api/auth/csrf/` to establish the cookie and obtain the token. A guest uses the same CSRF check as a signed-in user. The existing frontend API helper already handles same-origin cookies and FormData. User-plant writes still require a signed-in session and go through the existing `/api/plants/` routes with their usual permissions.

```sh
base_url=http://127.0.0.1:5173
cookie_jar=$(mktemp)
csrf=$(curl -fsS --cookie-jar "$cookie_jar" "$base_url/api/auth/csrf/" |
  backend/.venv/bin/python -c 'import json, sys; print(json.load(sys.stdin)["csrfToken"])')
curl --fail-with-body --cookie "$cookie_jar" \
  --header "X-CSRFToken: $csrf" \
  --header "Origin: $base_url" \
  --form "image=@/absolute/path/to/plant.jpg" "$base_url/api/recognition/"
rm -f "$cookie_jar"
```

The upload contract allows one single-frame JPEG, PNG or WebP, at most 5,242,880 file bytes, at most 5,308,416 total request bytes, at most 16 million decoded pixels and at least 224 pixels on each oriented edge. Django checks the declared length and multipart type before parsing. Eligibility comes from the decoded image container and pixels. Additional files and scalar fields are rejected.

## Response

- `request_id` is a per-request UUID also sent in `X-Request-ID`. Recognition responses use `Cache-Control: no-store`.
- `model` has `id`, `version` and `checkpoint_sha256`. `device` is the configured execution device. `vocabulary_size` is 10.
- `predictions` holds exactly three items, with `rank`, `class_index`, `scientific_name`, `common_name`, `model_score` and `species_id`. The server ranks by descending score with ascending class index for ties. `species_id` is a current PlantPal species primary key only when the verified slug and scientific name both match. Otherwise it is null.
- `score_kind` is `uncalibrated_softmax`. The values express relative model scores over the frozen vocabulary. A valid input outside that vocabulary can still score highly.
- `recognition_status` is `suggestions_only`, `user_confirmation_required` is true, and `confirmed_species` is null. `scope_warning` supplies Chinese and English scope copy. Care and pot actions remain separate from the response.

Captured CPU response for the first permitted validation image through Vite:

| Rank | Class | Scientific name | Common name | Model score | Test database species ID |
| ---: | ---: | --- | --- | ---: | ---: |
| 1 | 0 | Monstera deliciosa | Swiss cheese plant | 0.7358158826828003 | 1 |
| 2 | 6 | Ficus elastica | Rubber plant | 0.16642801463603973 | 4 |
| 3 | 2 | Spathiphyllum wallisii | Wallis peace lily | 0.05471876636147499 | 5 |

The full JSON receipt is in `.verification/phase9b/example_recognition_response.json`. The IDs in the receipt come from the disposable database.

## Errors

DRF errors use `{"error":{"code":"…","message":{"zh":"…","en":"…"},"fields":{…}}}`. Use the error code and status for handling.

| Status | Codes or condition |
| ---: | --- |
| 400 | `image_required`, `invalid_image`, `image_too_small`, `invalid_request`, `parse_error` |
| 403 | `permission_denied` for failed CSRF |
| 404 | `recognition_disabled` on POST |
| 405 | `method_not_allowed` |
| 411 | `length_required` |
| 413 | `request_too_large`, `file_too_large`, `pixel_limit` |
| 415 | `multipart_required`, `unsupported_format`, `animated_image` |
| 429 | `service_busy` plus `Retry-After: 1` |
| 503 | `recognition_unavailable` when model initialization or execution fails |

Checks that rely only on headers and feature settings can reject a request before CSRF. At the WSGI application boundary, framing headers may already be normalized. The ingress server must enforce duplicate-header and transfer framing rules, total bytes and read timeouts for a network-facing deployment. Loopback Django/Vite development serving may close a connection when rejecting an oversized request during transmission. A client may see a transport error in that case.
