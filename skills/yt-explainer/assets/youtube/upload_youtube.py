"""Upload videos, thumbnails, .srt captions, and channel banners to YouTube via Data API v3."""
import argparse
import json
import time
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
import googleapiclient.discovery
from googleapiclient.http import MediaFileUpload


def get_youtube_client(token_path: Path):
    if not token_path.exists():
        raise FileNotFoundError(f"Missing {token_path}. Run auth_youtube.py first.")
    creds = Credentials.from_authorized_user_file(str(token_path))
    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
        token_path.write_text(creds.to_json())
    return googleapiclient.discovery.build("youtube", "v3", credentials=creds)


def verify_channel(youtube, expected_channel_id: str) -> dict:
    resp = youtube.channels().list(mine=True, part="id,snippet,brandingSettings,contentDetails").execute()
    items = resp.get("items", [])
    if not items:
        raise RuntimeError("No channel found for token (channels.list(mine=True) returned 0 items).")
    ch = items[0]
    if expected_channel_id and ch["id"] != expected_channel_id:
        raise RuntimeError(f"Authorized channel {ch['id']} does not match --expected-channel-id {expected_channel_id}")
    return ch


def upload_banner(youtube, channel_item: dict, banner_path: Path) -> dict:
    mime = "image/jpeg" if banner_path.suffix.lower() in (".jpg", ".jpeg") else "image/png"
    banner_resp = youtube.channelBanners().insert(
        media_body=MediaFileUpload(str(banner_path), mimetype=mime)
    ).execute()
    banner_url = banner_resp["url"]

    # Preserve existing brandingSettings.channel (keywords, description, etc.) so update doesn't drop them.
    existing_channel_cfg = channel_item.get("brandingSettings", {}).get("channel", {})
    update_resp = youtube.channels().update(
        part="brandingSettings",
        body={
            "id": channel_item["id"],
            "brandingSettings": {
                "channel": existing_channel_cfg,
                "image": {"bannerExternalUrl": banner_url},
            },
        },
    ).execute()
    return {
        "banner_external_url": banner_url,
        "updated_image_settings": update_resp.get("brandingSettings", {}).get("image", {}),
    }


def upload_episode(
    youtube,
    video_path: Path,
    title: str,
    description: str,
    tags: list[str],
    thumbnail_path: Path | None,
    captions_path: Path | None,
    privacy: str,
    category_id: str,
    made_for_kids: bool,
    notify_subscribers: bool,
) -> dict:
    snippet = {
        "title": title,
        "description": description,
        "defaultLanguage": "en",
        "defaultAudioLanguage": "en",
    }
    if tags:
        snippet["tags"] = tags
    if category_id:
        snippet["categoryId"] = category_id

    body = {
        "snippet": snippet,
        "status": {
            "privacyStatus": privacy,
            "selfDeclaredMadeForKids": made_for_kids,
        },
    }
    media = MediaFileUpload(
        str(video_path),
        mimetype="video/mp4",
        chunksize=4 * 1024 * 1024,
        resumable=True,
    )
    request = youtube.videos().insert(
        part="snippet,status",
        body=body,
        media_body=media,
        notifySubscribers=notify_subscribers,
    )
    response = None
    while response is None:
        status, response = request.next_chunk()
        if status:
            print(f"upload progress: {int(status.progress() * 100)}%", flush=True)

    video_id = response["id"]
    print(f"video uploaded: {video_id}", flush=True)

    thumb_items = 0
    if thumbnail_path:
        thumb_mime = "image/jpeg" if thumbnail_path.suffix.lower() in (".jpg", ".jpeg") else "image/png"
        thumb_resp = youtube.thumbnails().set(
            videoId=video_id,
            media_body=MediaFileUpload(str(thumbnail_path), mimetype=thumb_mime),
        ).execute()
        thumb_items = len(thumb_resp.get("items", []))
        print("thumbnail set", flush=True)

    cap_id = None
    if captions_path:
        cap_resp = youtube.captions().insert(
            part="snippet",
            body={
                "snippet": {
                    "videoId": video_id,
                    "language": "en",
                    "name": "",
                    "isDraft": False,
                }
            },
            media_body=MediaFileUpload(str(captions_path), mimetype="application/octet-stream"),
        ).execute()
        cap_id = cap_resp["id"]
        print(f"captions uploaded: {cap_id}", flush=True)

    # Note: YouTube may take a few seconds after videos.insert for tags/thumbnails to propagate to videos.list.
    time.sleep(3)
    verify_v = youtube.videos().list(id=video_id, part="snippet,status").execute()["items"][0]
    verify_c = youtube.captions().list(videoId=video_id, part="snippet").execute()["items"]
    return {
        "video_id": video_id,
        "studio_url": f"https://studio.youtube.com/video/{video_id}/edit",
        "title": verify_v["snippet"]["title"],
        "privacyStatus": verify_v["status"]["privacyStatus"],
        "madeForKids": verify_v["status"].get("madeForKids"),
        "tags_count": len(verify_v["snippet"].get("tags", [])),
        "thumbnail_items": thumb_items,
        "captions": [{"id": c["id"], "language": c["snippet"]["language"], "status": c["snippet"].get("status")} for c in verify_c],
    }


def inspect_channel(youtube, ch: dict) -> dict:
    uploads_pl = ch["contentDetails"]["relatedPlaylists"]["uploads"]
    items = youtube.playlistItems().list(playlistId=uploads_pl, part="snippet,status", maxResults=20).execute().get("items", [])
    return {
        "channel_id": ch["id"],
        "title": ch["snippet"]["title"],
        "customUrl": ch["snippet"].get("customUrl"),
        "keywords": ch.get("brandingSettings", {}).get("channel", {}).get("keywords"),
        "bannerExternalUrl": ch.get("brandingSettings", {}).get("image", {}).get("bannerExternalUrl"),
        "recent_videos": [
            {
                "video_id": it["snippet"]["resourceId"]["videoId"],
                "title": it["snippet"]["title"],
                "privacyStatus": it["status"]["privacyStatus"],
            }
            for it in items
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Headless YouTube Studio uploader via YouTube Data API v3.")
    parser.add_argument("--creds-dir", default=".credentials", help="Directory containing token.json")
    parser.add_argument("--expected-channel-id", default="", help="Assert authorized UC... channel ID matches")
    parser.add_argument("--inspect", action="store_true", help="Print channel info and recent videos")
    parser.add_argument("--banner", default="", help="Upload and bind channel banner image (PNG/JPG, 2560x1440)")
    parser.add_argument("--video", default="", help="Path to MP4 video file")
    parser.add_argument("--title", default="", help="Video title")
    parser.add_argument("--description", default="", help="Video description text")
    parser.add_argument("--description-file", default="", help="Path to UTF-8 text file for video description")
    parser.add_argument("--tags", default="", help="Comma-separated video tags")
    parser.add_argument("--thumbnail", default="", help="Optional custom thumbnail PNG/JPG (<2MB)")
    parser.add_argument("--captions", default="", help="Optional English .srt subtitle file")
    parser.add_argument("--privacy", default="private", choices=["private", "unlisted", "public"], help="Initial visibility (default: private)")
    parser.add_argument("--category-id", default="", help="Optional YouTube categoryId (e.g. 27 for Education)")
    parser.add_argument("--made-for-kids", action="store_true", help="Mark selfDeclaredMadeForKids=true (default: false)")
    parser.add_argument("--notify-subscribers", action="store_true", help="Notify subscribers on insert (default: false)")
    args = parser.parse_args()

    token_path = Path(args.creds_dir).expanduser().resolve() / "token.json"
    youtube = get_youtube_client(token_path)
    ch = verify_channel(youtube, args.expected_channel_id)

    result = {}
    if args.inspect:
        result["inspect"] = inspect_channel(youtube, ch)

    if args.banner:
        result["banner"] = upload_banner(youtube, ch, Path(args.banner).expanduser().resolve())

    if args.video:
        if not args.title:
            raise ValueError("--title is required when uploading --video")
        desc = Path(args.description_file).read_text(encoding="utf-8") if args.description_file else args.description
        tags = [t.strip() for t in args.tags.split(",") if t.strip()]
        result["episode"] = upload_episode(
            youtube=youtube,
            video_path=Path(args.video).expanduser().resolve(),
            title=args.title,
            description=desc,
            tags=tags,
            thumbnail_path=Path(args.thumbnail).expanduser().resolve() if args.thumbnail else None,
            captions_path=Path(args.captions).expanduser().resolve() if args.captions else None,
            privacy=args.privacy,
            category_id=args.category_id,
            made_for_kids=args.made_for_kids,
            notify_subscribers=args.notify_subscribers,
        )

    if not result:
        parser.print_help()
        return

    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
