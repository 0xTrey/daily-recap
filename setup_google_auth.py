#!/usr/bin/env python3
"""
Google API Authentication Setup for Daily Recap.

Adapted from weekly-report/setup_google_auth.py.
Runs OAuth flow and saves token.json to this project root.

Prerequisites:
1. credentials.json symlinked from ~/weekly-report/credentials.json
2. Google Cloud project with Calendar, Gmail, Docs, Drive APIs enabled
"""

import os
import stat
import sys
from pathlib import Path

SCOPES = [
    "https://www.googleapis.com/auth/calendar.readonly",
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/documents",
    "https://www.googleapis.com/auth/drive.readonly",
    "https://www.googleapis.com/auth/drive.file",
]

PROJECT_ROOT = Path(__file__).parent


def _write_token(token_path: Path, token_json: str) -> None:
    """Write the OAuth token so only the current user can read it."""
    token_path.parent.mkdir(parents=True, exist_ok=True)
    fd = _open_token(token_path, os.O_WRONLY | os.O_CREAT)
    try:
        os.ftruncate(fd, 0)
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            fd = -1
            handle.write(token_json)
    finally:
        if fd >= 0:
            os.close(fd)


def _restrict_token_file(token_path: Path) -> None:
    """Tighten an existing token before it is read, even if it is still valid."""
    fd = _open_token(token_path, os.O_RDONLY)
    os.close(fd)


def _open_token(token_path: Path, flags: int) -> int:
    if token_path.is_symlink():
        raise ValueError("Refusing a symlinked OAuth token path")
    fd = os.open(token_path, flags | getattr(os, "O_NOFOLLOW", 0), 0o600)
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise ValueError("OAuth token path must be a regular file")
        os.fchmod(fd, 0o600)
        return fd
    except BaseException:
        os.close(fd)
        raise


def check_dependencies():
    missing = []
    try:
        from google.oauth2.credentials import Credentials  # noqa: F401
    except ImportError:
        missing.append("google-auth")
    try:
        from google_auth_oauthlib.flow import InstalledAppFlow  # noqa: F401
    except ImportError:
        missing.append("google-auth-oauthlib")
    try:
        from googleapiclient.discovery import build  # noqa: F401
    except ImportError:
        missing.append("google-api-python-client")

    if missing:
        print(f"Missing packages. Install with: pip install {' '.join(missing)}")
        sys.exit(1)


def setup_credentials():
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from google.auth.transport.requests import Request

    credentials_path = PROJECT_ROOT / "credentials.json"
    token_path = PROJECT_ROOT / "token.json"

    if not credentials_path.exists():
        print("credentials.json not found.")
        print(f"Symlink it from weekly-report: ln -s ~/weekly-report/credentials.json {credentials_path}")
        sys.exit(1)

    creds = None
    if token_path.exists() or token_path.is_symlink():
        _restrict_token_file(token_path)
        creds = Credentials.from_authorized_user_file(str(token_path), SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            print("Refreshing expired credentials...")
            creds.refresh(Request())
        else:
            print("Starting OAuth flow - a browser window will open.")
            flow = InstalledAppFlow.from_client_secrets_file(str(credentials_path), SCOPES)
            creds = flow.run_local_server(port=0)

        _write_token(token_path, creds.to_json())
        print(f"Credentials saved to {token_path}")

    return creds


def verify_access(creds):
    from googleapiclient.discovery import build

    print("Verifying API access...")

    apis = [
        ("Calendar", lambda: build("calendar", "v3", credentials=creds).calendarList().list(maxResults=1).execute()),
        ("Gmail", lambda: build("gmail", "v1", credentials=creds).users().getProfile(userId="me").execute()),
        ("Docs", lambda: build("docs", "v1", credentials=creds)),
        ("Drive", lambda: build("drive", "v3", credentials=creds).files().list(pageSize=1).execute()),
    ]

    for name, test_fn in apis:
        try:
            test_fn()
            print(f"  {name} API: OK")
        except Exception as e:
            print(f"  {name} API: FAILED - {e}")


def main():
    print("Daily Recap - Google API Auth Setup")
    print("=" * 40)
    check_dependencies()
    creds = setup_credentials()
    verify_access(creds)
    print("\nSetup complete. You can now run: python daily_recap.py")


if __name__ == "__main__":
    main()
