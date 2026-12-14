"""One-time Desktop OAuth 2.0 authorization for YouTube Data API v3 with Brand Account verification."""
import argparse
import json
import os
from pathlib import Path

import googleapiclient.discovery
from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = [
    "https://www.googleapis.com/auth/youtube",
    "https://www.googleapis.com/auth/youtube.force-ssl",
    "https://www.googleapis.com/auth/youtube.upload",
]


def main() -> None:
    parser = argparse.ArgumentParser(description="Authorize a YouTube channel via Google Desktop OAuth 2.0.")
    parser.add_argument("--creds-dir", default=".credentials", help="Directory containing client_secret.json (token.json saved here)")
    parser.add_argument("--expected-channel-id", default="", help="Optional UC... channel ID to verify after consent")
    parser.add_argument("--no-browser", action="store_true", help="Print the OAuth URL without launching the default browser")
    args = parser.parse_args()

    creds_dir = Path(args.creds_dir).expanduser().resolve()
    client_secret = creds_dir / "client_secret.json"
    token_file = creds_dir / "token.json"

    if not client_secret.exists():
        raise FileNotFoundError(
            f"Missing {client_secret}. Download a Desktop App OAuth client JSON from Google Cloud Console and add the channel owner as a Test User."
        )

    os.chmod(client_secret, 0o600)
    flow = InstalledAppFlow.from_client_secrets_file(str(client_secret), SCOPES)
    creds = flow.run_local_server(
        host="localhost",
        port=0,
        open_browser=not args.no_browser,
        access_type="offline",
        prompt="select_account consent",
    )
    token_file.write_text(creds.to_json())
    os.chmod(token_file, 0o600)
    print(f"Saved OAuth token to {token_file} (0600)")

    yt = googleapiclient.discovery.build("youtube", "v3", credentials=creds)
    ch_resp = yt.channels().list(mine=True, part="id,snippet").execute()
    items = ch_resp.get("items", [])
    if not items:
        raise RuntimeError(
            "OAuth succeeded, but channels.list(mine=True) returned 0 channels. "
            "Re-run with --no-browser, open the URL in the Chrome profile owning the channel, "
            "and select the Brand Account / YouTube channel (not the empty personal Google account) on Google's chooser."
        )

    channel = items[0]
    cid = channel["id"]
    title = channel["snippet"]["title"]
    custom_url = channel["snippet"].get("customUrl", "")
    print(json.dumps({"authorized_channel_id": cid, "title": title, "customUrl": custom_url}, indent=2))

    if args.expected_channel_id and cid != args.expected_channel_id:
        raise RuntimeError(f"Channel mismatch: got {cid} ({title}), expected {args.expected_channel_id}")


if __name__ == "__main__":
    main()
