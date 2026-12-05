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

Run the tests with `pip install pytest && pytest`.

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
