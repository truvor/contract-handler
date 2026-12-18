# FastAPI Starter

Deploy your [FastAPI](https://fastapi.tiangolo.com/) project to Vercel with zero configuration.

[![Deploy with Vercel](https://vercel.com/button)](https://vercel.com/new/clone?repository-url=https://github.com/vercel/vercel/tree/main/examples/fastapi&template=fastapi)

_Live Example: https://vercel-plus-fastapi.vercel.app/_

Visit the [FastAPI documentation](https://fastapi.tiangolo.com/) to learn more.

## Getting Started

Install the required dependencies:

```bash
python -m venv .venv
source .venv/bin/activate
pip install .
```

Or, if using [uv](https://docs.astral.sh/uv/):

```bash
uv sync
```


## Dropbox credentials

License PDFs are uploaded to Dropbox. Short-lived `sl.` access tokens expire
after about 4 hours, so the app uses a refresh token instead. Set these in
`.env` and in the Vercel project's environment variables:

```
DROPBOX_APP_KEY=...
DROPBOX_APP_SECRET=...
DROPBOX_REFRESH_TOKEN=...
```

Get the refresh token once with `python get_dropbox_refresh_token.py`.
`DROPBOX_TOKEN` (a plain access token) still works as a fallback but will expire.

## Server-to-server calls

`POST /purchase` accepts either a logged-in buyer's Supabase token
(`Authorization: Bearer <token>`) or, for calls from the store's own server
such as its Stripe webhook, a shared secret:

```
X-Internal-Key: <CONTRACT_HANDLER_SECRET>
```

Set `CONTRACT_HANDLER_SECRET` to the same long random value (for example
`openssl rand -hex 32`) in this project's and the store's Vercel environment
variables. If it is empty, secret auth is off. A wrong key returns 401 and never
falls back to the user token. Other endpoints still require a user token.

The store sends `{"beat_id": "...", "purchase_id": "..."}`; both are optional
and not used by the license yet.

## Contracts

The store calls these endpoints from its server. Both accept only
`X-Internal-Key: <CONTRACT_HANDLER_SECRET>`; a Supabase user token gets 401.

### `POST /contracts`

Renders a purchase's contract, stores it privately and returns where it is.
The body is the contract payload (`contracts/models.py` `ContractData`, samples in
`tests/payloads/basic.json` and `tests/payloads/exclusive.json`). Unknown fields and
datetimes without a time zone return 422.

The call is idempotent per purchase: if the file already exists it is returned
with `created: false` and nothing is rendered again.

```json
{
  "contract_number": "QB-2026-000042",
  "pdf_pathname": "contracts/<purchase_id>/QB-2026-000042-v1.pdf",
  "sha256": "<hex>",
  "size": 48213,
  "template_version": "v1",
  "created": true
}
```

Errors:

| Status | Body | Meaning |
|---|---|---|
| 401 | | Missing or wrong internal key |
| 422 | `{"code": "unsupported_characters", "field": "buyer.legal_name"}` | Ask the buyer for a Latin spelling |
| 422 | `{"code": "unknown_template_version"}` | No template for `license.contract_template_version` |
| 422 | pydantic details | Malformed payload |
| 502 | `{"code": "storage_error"}` | Blob failed; the store's webhook should fail so Stripe retries |

Logs carry the purchase id and error code only, never the buyer's name or email.

### `POST /contracts/preview`

Returns a sample contract PDF for one tier, with a SAMPLE watermark and contract
number `QB-SAMPLE`. Nothing is stored. `license` and `beat` are required;
`buyer`, `acceptance`, `order_number` and `purchased_at` are optional and default to
fixed sample values, so the same body always gives the same bytes. The response is
`application/pdf`, `Content-Disposition: inline; filename="sample-<tier_slug>.pdf"`,
`Cache-Control: private, max-age=0`.

### Private Blob storage

Contracts go to the store's private Vercel Blob store (`quodis-beats-private`) at
`contracts/<purchase_id>/<contract_number>-<template_version>.pdf`, and are never
overwritten. The store signs download URLs; this service only writes and reads.

To set it up, open the Blob store in the Vercel dashboard (Storage) and connect it
to the contract-handler project. That adds `BLOB_STORE_ID`, and the SDK signs in
with the project's OIDC token, so no secret is needed on Vercel. Locally, set
`BLOB_READ_WRITE_TOKEN` in `.env` (from the store's settings) to use the real store;
tests use in-memory storage, and the one Blob round-trip test is skipped without
that token.

## Running Locally

Start the development server on http://0.0.0.0:5001

```bash
python main.py
# using uv:
uv run main.py
```

When you make changes to your project, the server will automatically reload.

## Deploying to Vercel

Deploy your project to Vercel with the following command:

```bash
npm install -g vercel
vercel --prod
```

Or `git push` to your repository with our [git integration](https://vercel.com/docs/deployments/git).

To view the source code for this template, [visit the example repository](https://github.com/vercel/vercel/tree/main/examples/fastapi).
