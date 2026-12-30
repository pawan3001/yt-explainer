"""Upload videos, thumbnails, .srt captions, and channel banners to YouTube via Data API v3."""
import argparse
import json
import sys
import time
from pathlib import Path

from google.auth.exceptions import RefreshError
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
import googleapiclient.discovery
from googleapiclient.http import MediaFileUpload


def get_youtube_client(token_path: Path):
    if not token_path.exists():
        raise FileNotFoundError(f"Missing {token_path}. Run auth_youtube.py first.")
    creds = Credentials.from_authorized_user_file(str(token_path))
    if creds.expired and creds.refresh_token:
        try:
            creds.refresh(Request())
        except RefreshError as exc:
            creds_dir = token_path.parent
            raise RuntimeError(
                f"YouTube OAuth token in {token_path} expired or was revoked ({exc}). "
                f"Re-authorize via: auth_youtube.py --creds-dir {creds_dir} --no-browser "
                "(Tip: publish the OAuth app in Google Cloud Console to avoid 7-day Testing-mode expiry.)"
            ) from exc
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


def wait_for_processing(youtube, video_id: str, timeout_s: int = 300) -> str:
    """Poll until YouTube finishes processing video_id (required before Shorts thumbnails.set)."""
    start = time.time()
    while time.time() - start < timeout_s:
        items = youtube.videos().list(id=video_id, part="processingDetails,status").execute().get("items", [])
        if not items:
            raise RuntimeError(f"Video {video_id} not found while waiting for processing.")
        proc = items[0].get("processingDetails", {}).get("processingStatus")
        up = items[0].get("status", {}).get("uploadStatus")
        if proc == "succeeded" or up == "processed":
            print(f"processing succeeded ({int(time.time() - start)}s)", flush=True)
            return proc or up
        if proc in ("failed", "terminated") or up in ("failed", "rejected"):
            raise RuntimeError(f"Video {video_id} processing failed: processingStatus={proc}, uploadStatus={up}")
        time.sleep(5)
    print(f"warning: processing poll timed out after {timeout_s}s; proceeding with thumbnails.set", flush=True)
    return "timeout"


def set_thumbnail(youtube, video_id: str, thumbnail_path: Path, wait_timeout_s: int = 300) -> dict:
    """Attach a custom thumbnail after processing completes so Shorts populate shortsAspectRatio."""
    if wait_timeout_s > 0:
        wait_for_processing(youtube, video_id, timeout_s=wait_timeout_s)
    thumb_mime = "image/jpeg" if thumbnail_path.suffix.lower() in (".jpg", ".jpeg") else "image/png"
    thumb_resp = youtube.thumbnails().set(
        videoId=video_id,
        media_body=MediaFileUpload(str(thumbnail_path), mimetype=thumb_mime),
    ).execute()
    items = thumb_resp.get("items", [])
    print(f"thumbnail set (items={len(items)})", flush=True)
    time.sleep(2)
    verify_v = youtube.videos().list(id=video_id, part="snippet,status").execute()["items"][0]
    thumbs = verify_v["snippet"].get("thumbnails", {})
    return {
        "video_id": video_id,
        "thumbnail_items": len(items),
        "thumbnail_keys": list(thumbs.keys()),
        "shorts_aspect_ratio": thumbs.get("shortsAspectRatio"),
    }


def upload_captions(youtube, video_id: str, captions_path: Path) -> str:
    """Upload an English .srt caption track to video_id and return its caption ID."""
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
    return cap_id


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
    thumbnail_wait_timeout: int = 300,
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

    if captions_path:
        upload_captions(youtube, video_id, captions_path)

    thumb_info = {}
    if thumbnail_path:
        # Poll processingStatus == succeeded before thumbnails.set so Shorts also get shortsAspectRatio.
        thumb_info = set_thumbnail(youtube, video_id, thumbnail_path, wait_timeout_s=thumbnail_wait_timeout)
    else:
        # Note: YouTube may take a few seconds after videos.insert for tags to propagate to videos.list.
        time.sleep(3)

    verify_v = youtube.videos().list(id=video_id, part="snippet,status").execute()["items"][0]
    verify_c = youtube.captions().list(videoId=video_id, part="snippet").execute()["items"]
    thumbs = verify_v["snippet"].get("thumbnails", {})
    return {
        "video_id": video_id,
        "studio_url": f"https://studio.youtube.com/video/{video_id}/edit",
        "title": verify_v["snippet"]["title"],
        "privacyStatus": verify_v["status"]["privacyStatus"],
        "madeForKids": verify_v["status"].get("madeForKids"),
        "tags_count": len(verify_v["snippet"].get("tags", [])),
        "thumbnail_items": thumb_info.get("thumbnail_items", 0),
        "thumbnail_keys": list(thumbs.keys()),
        "shorts_aspect_ratio": thumbs.get("shortsAspectRatio"),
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


def run_export_checks(args) -> None:
    """Stop here when the finished MP4 is not fit to upload."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
    import preupload_check as pre

    resolve = lambda p: Path(p).expanduser().resolve() if p else None
    try:
        report = pre.check(resolve(args.video), film=resolve(args.film), captions=resolve(args.captions))
    except pre.NotChecked as exc:
        raise SystemExit(f"Not uploaded, export checks could not run: {exc}") from exc
    pre.show(report)
    if not report["ok"]:
        raise SystemExit("Not uploaded: export checks failed.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Headless YouTube Studio uploader via YouTube Data API v3.")
    parser.add_argument("--creds-dir", default=".credentials", help="Directory containing token.json")
    parser.add_argument("--expected-channel-id", default="", help="Assert authorized UC... channel ID matches")
    parser.add_argument("--inspect", action="store_true", help="Print channel info and recent videos")
    parser.add_argument("--banner", default="", help="Upload and bind channel banner image (PNG/JPG, 2560x1440)")
    parser.add_argument("--video", default="", help="Path to MP4 video file")
    parser.add_argument("--video-id", default="", help="Existing YouTube video ID to update with --thumbnail or --captions")
    parser.add_argument("--title", default="", help="Video title")
    parser.add_argument("--description", default="", help="Video description text")
    parser.add_argument("--description-file", default="", help="Path to UTF-8 text file for video description")
    parser.add_argument("--tags", default="", help="Comma-separated video tags")
    parser.add_argument("--thumbnail", default="", help="Optional custom thumbnail PNG/JPG (<2MB)")
    parser.add_argument("--thumbnail-wait-timeout", type=int, default=300, help="Seconds to wait for processingStatus=succeeded before thumbnails.set (0 to skip; default: 300)")
    parser.add_argument("--captions", default="", help="Optional English .srt subtitle file")
    parser.add_argument("--privacy", default="private", choices=["private", "unlisted", "public"], help="Initial visibility (default: private)")
    parser.add_argument("--category-id", default="", help="Optional YouTube categoryId (e.g. 27 for Education)")
    parser.add_argument("--made-for-kids", action="store_true", help="Mark selfDeclaredMadeForKids=true (default: false)")
    parser.add_argument("--notify-subscribers", action="store_true", help="Notify subscribers on insert (default: false)")
    parser.add_argument("--film", default="", help="Short only: folder with the film's index.html, to check caption position too")
    parser.add_argument("--skip-export-checks", action="store_true", help="Upload even though the export checks fail or cannot run (only when the user has said so)")
    args = parser.parse_args()

    # Export checks (loudness, silent track, duration, frame size) run before anything contacts YouTube.
    if args.video and not args.skip_export_checks:
        run_export_checks(args)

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
            thumbnail_wait_timeout=args.thumbnail_wait_timeout,
        )
    elif args.video_id:
        upd = {"video_id": args.video_id}
        if args.thumbnail:
            upd["thumbnail"] = set_thumbnail(
                youtube,
                args.video_id,
                Path(args.thumbnail).expanduser().resolve(),
                wait_timeout_s=args.thumbnail_wait_timeout,
            )
        if args.captions:
            upd["caption_id"] = upload_captions(
                youtube,
                args.video_id,
                Path(args.captions).expanduser().resolve(),
            )
        result["update"] = upd

    if not result:
        parser.print_help()
        return

    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
