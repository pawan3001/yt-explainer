# Set up YouTube uploads (one time, ~15 minutes)

This plugin ships the upload **tools**, not any YouTube **access**. To let it upload to *your* channel, you create your own Google sign-in app once and approve it. Your login is saved only on your machine, and it can only reach channels your Google account controls.

## 1. Get your channel ready (YouTube Studio)
1. Create your channel if you don't have one: <https://www.youtube.com/create_channel>.
2. In **Studio → Settings → Channel → Feature eligibility**, verify your phone number. Without this, custom thumbnails fail.

## 2. Create your Google sign-in app (Google Cloud Console)
1. Go to <https://console.cloud.google.com/> and create a new project (any name, e.g. `my-channel-uploads`).
2. **APIs & Services → Library**: search **YouTube Data API v3** and click **Enable**.
3. **APIs & Services → OAuth consent screen**:
   - User type: **External**. Fill in an app name and your email.
   - Under **Test users**, add the Google account that owns your channel.
   - Optional but recommended: click **Publish app**. In Testing mode Google signs you out every 7 days. Publishing makes it last until you revoke it, and you don't need Google's review for your own use. You'll see an "unverified app" warning once; click **Advanced → Go to (app name)**.
4. **APIs & Services → Credentials → Create credentials → OAuth client ID**: application type **Desktop app**. Click **Download JSON**.

## 3. Put the file in your project
In the folder where you make videos:

```sh
mkdir -p .credentials && chmod 700 .credentials
mv ~/Downloads/client_secret_*.json .credentials/client_secret.json
chmod 600 .credentials/client_secret.json
echo ".credentials/" >> .gitignore
```

**Never commit or share `.credentials/`.** Anyone with these files can upload to your channel.

## 4. Install the helpers and sign in once
```sh
python3 -m venv .venv
.venv/bin/pip install -r <plugin-dir>/skills/yt-explainer/assets/youtube/requirements.txt
.venv/bin/python <plugin-dir>/skills/yt-explainer/assets/youtube/auth_youtube.py --creds-dir .credentials --no-browser
```

1. Open the printed link and sign in.
2. On the account chooser, pick your **channel**. If your channel is a Brand Account, pick the channel, not your personal profile.
3. Allow access.

The script saves `.credentials/token.json` and prints your channel ID (`UC…`). Keep that ID; the agent uses it to make sure uploads go to the right channel.

**Signing in from your phone (remote sessions):** the last page will fail to load, with an address starting `http://localhost:<port>/?state=…&code=…`. That's expected. Copy the whole address and paste it to the agent; it finishes the sign-in on your computer. The code works once and expires in minutes.

## 5. Upload
Ask the agent to upload your episode, or run it yourself:

```sh
.venv/bin/python <plugin-dir>/skills/yt-explainer/assets/youtube/upload_youtube.py \
  --creds-dir .credentials --expected-channel-id UC... \
  --video my-video.mp4 --title "My Title" --description-file description.txt \
  --tags "tag one,tag two" --thumbnail thumbnail.png --captions subtitles_en.srt \
  --privacy private
```

Uploads are **private** by default, so you review them in Studio before publishing.

## Troubleshooting
| Message | Fix |
|---|---|
| `invalid_grant: Token has been expired or revoked` | Run step 4's sign-in again. To stop it recurring, publish the app (step 2.3). |
| `access_denied` / "app has not completed verification" | Add your account as a **Test user** (step 2.3), or publish the app. |
| Channel ID doesn't match, or `totalResults: 0` | You picked your personal profile; sign in again and choose the channel. |
| Thumbnail upload refused | Verify your phone number in Studio (step 1.2). |
| Uploads stay private after publishing | YouTube can lock API uploads from unverified apps to private. Apply for the [YouTube API audit](https://support.google.com/youtube/contact/yt_api_form) or publish manually in Studio. |
| `quotaExceeded` | The default quota (10,000 units/day) allows about 6 uploads a day. Wait until midnight Pacific time. |

**Shorts thumbnails:** Shorts take a custom thumbnail too. Make it `1080×1920` (`9:16`). YouTube only applies it once the video has finished processing: if `thumbnails.set` runs earlier, the Shorts version (`shortsAspectRatio`, `sardefault.jpg`) is left out. The upload command above waits for `processingStatus: succeeded` before it sends `--thumbnail`. Use `--thumbnail-wait-timeout` to change how long it waits (default 300 s). To add or replace the thumbnail on a Short that is already uploaded:

```sh
.venv/bin/python <plugin-dir>/skills/yt-explainer/assets/youtube/upload_youtube.py \
  --creds-dir .credentials --video-id <SHORT_ID> --thumbnail thumbnail_short.png
```

You can also change it by hand in the YouTube mobile app (Edit → thumbnail).
