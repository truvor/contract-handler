"""One-time helper: obtain a long-lived Dropbox refresh token.

Usage:
    python get_dropbox_refresh_token.py            # print the token
    python get_dropbox_refresh_token.py --write-env  # save it to .env instead

Needs DROPBOX_APP_KEY and DROPBOX_APP_SECRET (from .env or the prompt).
Find them at https://www.dropbox.com/developers/apps -> your app -> Settings.
The app needs the files.content.write and sharing.write permissions.

Put the result in DROPBOX_REFRESH_TOKEN (locally in .env and in the Vercel
project's environment variables).
"""

import sys
from getpass import getpass
from pathlib import Path

from dropbox import Dropbox, DropboxOAuth2FlowNoRedirect

from config import settings

ENV_FILE = Path(__file__).resolve().parent / ".env"


def upsert_env(path: Path, values: dict[str, str]) -> None:
    lines = path.read_text(encoding="utf-8").splitlines() if path.exists() else []
    remaining = dict(values)
    out = []
    for line in lines:
        key = line.split("=", 1)[0].strip()
        if key in remaining:
            out.append(f'{key}="{remaining.pop(key)}"')
        else:
            out.append(line)
    out += [f'{k}="{v}"' for k, v in remaining.items()]
    path.write_text("\n".join(out) + "\n", encoding="utf-8")


def main() -> None:
    write_env = "--write-env" in sys.argv

    app_key = settings.DROPBOX_APP_KEY or input("Dropbox app key: ").strip()
    app_secret = settings.DROPBOX_APP_SECRET or getpass("Dropbox app secret (hidden): ").strip()

    flow = DropboxOAuth2FlowNoRedirect(
        app_key,
        consumer_secret=app_secret,
        token_access_type="offline",  # "offline" is what returns a refresh token
    )

    print("\n1. Open this URL and click Allow:\n")
    print(f"   {flow.start()}\n")
    code = input("2. Paste the authorization code here: ").strip()

    result = flow.finish(code)

    # Sanity check: the refresh token must work on its own.
    with Dropbox(
        oauth2_refresh_token=result.refresh_token,
        app_key=app_key,
        app_secret=app_secret,
    ) as dbx:
        account = dbx.users_get_current_account()
    print(f"\nRefresh token works (Dropbox account: {account.email}).")

    if write_env:
        upsert_env(
            ENV_FILE,
            {
                "DROPBOX_APP_KEY": app_key,
                "DROPBOX_APP_SECRET": app_secret,
                "DROPBOX_REFRESH_TOKEN": result.refresh_token,
            },
        )
        print(f"Saved DROPBOX_APP_KEY, DROPBOX_APP_SECRET, DROPBOX_REFRESH_TOKEN to {ENV_FILE}")
    else:
        print("DROPBOX_REFRESH_TOKEN=" + result.refresh_token)


if __name__ == "__main__":
    main()
