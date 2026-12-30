# YouTube Explainer Studio (`yt-explainer`)

A cross-agent skill and plugin bundle for producing deterministic, fact-checked YouTube explainer videos (`1920×1080`, `-14 LUFS`, `WHY`-hook thumbnails) in **any of the 99 [Lemo-Opuscar](https://github.com/lemomo-ai/lemo-opuscar) styles**.

## What's Inside

- `plugin.json` — Antigravity plugin manifest
- `.claude-plugin/plugin.json` & `.claude-plugin/marketplace.json` — Claude Code plugin & marketplace manifests
- `skills/yt-explainer/SKILL.md` — Portable episode production & YouTube publishing runbook (Antigravity, Claude Code, Codex CLI, Gemini CLI, Claude Desktop)
- `skills/sal/SKILL.md` & `skills/sal/scripts/collect_sessions.py` — Portable Skill Auto Learn (`sal`): auto-detects the active workspace across Antigravity and Claude Code, audits non-regressive improvements, and waits for explicit user approval before editing skills or pushing updates
- `skills/yt-explainer/assets/template/` — Complete style-agnostic episode pipeline (`timeline.js`, `mix.py`, `build.sh`, `make_storyboard.py`, `new_episode.sh`, multi-chapter `concat_chapters.sh`, `merge_srt.py` & `split_parts.sh`, `FACTS.md`, `TREATMENT.md`, `CREDITS`, self-hosted `Inter` OFL font, plus optional `swiss_ui.js` / `ease.js` 2D grid helpers)
- `skills/yt-explainer/assets/youtube/` — Headless YouTube Data API v3 CLI helpers (`auth_youtube.py`, `upload_youtube.py`, `requirements.txt`) for OAuth token setup, resumable draft uploads, thumbnails, `.srt` captions, and channel banners
- `skills/yt-explainer/assets/tools/` — Local helpers installed separately by `setup_tools.sh`: caption safe-area check and optional map/caption blocks ([HyperFrames](https://github.com/heygen-com/hyperframes), Apache-2.0), export checks before upload ([ffmpeg-skill](https://github.com/kajisho5/ffmpeg-skill), MIT), optional offline reference breakdown ([rea-video](https://github.com/JuneYaooo/rea-video), Apache-2.0). None of their code is included here

---

## Prerequisites (Required for Rendering)

Install these once on your machine before building videos:

1. **System tools:** `Node.js 20+`, `ffmpeg 7+`, `Python 3.11+` (or `uv`)
2. **Lemo-Opuscar library & voice tier:**
   ```sh
   git clone https://github.com/lemomo-ai/lemo-opuscar.git ~/lemo-opuscar
   cd ~/lemo-opuscar
   sh plugin/skills/lemo-opuscar/scripts/setup.sh deps voice
   ```
   *(If you keep Lemo-Opuscar elsewhere, set `export LEMO_OPUSCAR_HOME=/path/to/lemo-opuscar`.)*

---

## Install & Use Across Coding Agents

### 1. Google Antigravity (`agy` CLI, Desktop App & IDE)

Install directly from GitHub (or a local clone):
```sh
agy plugin install https://github.com/pawan3001/yt-explainer
```
*(Also make sure the `lemo-opuscar` plugin is installed and enabled.)*

**How to use:** In `agy` or the Antigravity app, type:
```text
/yt-explainer Create an explainer video on <topic or link>
```
Works identically whether your Antigravity model is set to **Gemini** or **Claude**.

---

### 2. Claude Code (`claude` CLI)

**Option A — As a Claude Code plugin (recommended):**
Inside `claude`, run:
```text
/plugin marketplace add lemomo-ai/lemo-opuscar
/plugin install lemo-opuscar@lemolab
/plugin marketplace add pawan3001/yt-explainer
/plugin install yt-explainer@yt-explainer
```

**Option B — As a personal skill:**
```sh
git clone https://github.com/pawan3001/yt-explainer.git /tmp/yt-explainer
mkdir -p ~/.claude/skills
cp -R /tmp/yt-explainer/skills/yt-explainer ~/.claude/skills/yt-explainer
```
*(If you use a custom config directory such as `~/.claude-personal`, copy into `~/.claude-personal/skills/yt-explainer` instead.)*

**How to use:** Run `/yt-explainer <topic or link>` inside Claude Code.

---

### 3. OpenAI Codex CLI (`codex`)

Codex CLI discovers skills in `~/.codex/skills/<name>/SKILL.md` (using the same `SKILL.md` format):
```sh
git clone https://github.com/pawan3001/yt-explainer.git /tmp/yt-explainer
mkdir -p ~/.codex/skills
cp -R /tmp/yt-explainer/skills/yt-explainer ~/.codex/skills/yt-explainer
```
*(Install `lemo-opuscar`'s skill into `~/.codex/skills/lemo-opuscar` as well if not already installed.)*

**How to use:** Mention `$yt-explainer` (or ask Codex to *"use the yt-explainer skill to create a video about <topic>"*).

---

### 4. Gemini CLI (`gemini`)

Copy the skill into your global or workspace `.gemini/skills/` (or `.agents/skills/`) folder:
```sh
git clone https://github.com/pawan3001/yt-explainer.git /tmp/yt-explainer
mkdir -p ~/.gemini/skills
cp -R /tmp/yt-explainer/skills/yt-explainer ~/.gemini/skills/yt-explainer
```

---

### 5. Claude Desktop

- **Drafting scripts, `FACTS.md`, `TREATMENT.md`, and `film.js`:** Zip `skills/yt-explainer/` (`zip -r yt-explainer-skill.zip skills/yt-explainer`) and upload it under **Settings → Capabilities → Skills**.
- **Full local rendering (`build.sh`):** Standard Claude Desktop chat runs in a cloud/isolated sandbox without `~/lemo-opuscar`, Chromium, or `ffmpeg`. To render videos from Claude Desktop, enable a local filesystem/shell MCP server (or Cowork local folder access) pointing at `~/lemo-opuscar` and your episodes directory.

---

## Episode Pipeline Summary

1. **Spawn:** `sh new_episode.sh <episode-slug> <parent-dir>` (or split `8+ min` deep dives into modular `ch01/`..`ch0N/` folders targeting `8:30–9:15` raw pacing so trimming gaps never drops below `8:00`, with shared Python audio mix helpers and per-chapter `assets/`).
2. **Select Style & Fact-Check:** Choose the best Lemo-Opuscar `STYLE.md` for the topic (compare 2 candidates if ambiguous) and verify all dates, counts, and myths in `FACTS.md` (explicitly trace end-to-end mechanics using analogies before jargon, and keep launch vs. release/first-flight years labeled).
3. **Treatment & Visuals:** Complete `TREATMENT.md` (3 candidate structures, benchmark, shot list, beat sheet, 120 BPM cue map, sound table) before coding. Maintain kinetic on-screen text/cards/motion choreography across all styles (including 3D maps, framed at country/continent scale with highlights), and optionally pair with style-matched editorial illustrations saved inside each episode/chapter `assets/` folder.
4. **Voice (`af_heart` default):** `./build.sh voice` → verify `0` Whisper `asr_check.py` mismatches (avoiding homophones and adding `"asr"` overrides for codes/rare names/ordinals) → sync `timeline.js` to `out/voices/dur.json` with tight inter-chapter gaps (`0.4–0.6 s`).
5. **Storyboard Gate:** `./build.sh storyboard` → review `storyboard_sheet.jpg` (or unified master storyboard sheet for multi-chapter builds; guard dark-side sun angles and `#000` fades) before full render.
6. **Master & Thumbnail:** `FPS=24 GRAIN=0 POSTER_T=4.5 ./build.sh` (set `FPS` and `GRAIN` per `STYLE.md`) → outputs `<slug>.mp4` (`-14 LUFS`, 0 black frames), `subtitles_en.srt`, `poster.jpg`, plus high-contrast `thumbnail.jpg` (`1920×1080`) & `thumbnail.png` (`1280×720`). For multi-chapter episodes, stitch with `concat_chapters.sh` (includes `silencedetect`), offset captions via `merge_srt.py`, and use `split_parts.sh` if a heavy 3D master exceeds `200 MB` for remote review.

*(Note: For YouTube Shorts (`<= 2 min`), let the user pick highlights from a timed outline, write a fresh cohesive script, sync beats to `words.json`, keep caption gaps `>= 0.7 s`, and render a dedicated `1080×1920` layout with `--size 1080x1920` with all captions at `y <= 1248`, checked by `safe_area_check.mjs`, rather than cropping `16:9`.)*

---

## YouTube Publishing (OAuth + Data API v3)

> **New here? Follow [YOUTUBE_SETUP.md](YOUTUBE_SETUP.md)** — simple one-time steps to connect *your own* channel. The plugin ships no YouTube access; each user creates their own Google sign-in app.

YouTube Studio blocks automated browser file uploads (`setInputFiles`), and YouTube's Data API v3 cannot create channels or set profile avatars. Use the hybrid flow built into `skills/yt-explainer/assets/youtube/`:

1. **In YouTube Studio (once):** Create the channel, verify a phone number under **Settings → Channel → Feature eligibility** (unlocks custom thumbnails), and upload your profile avatar (`avatar.png`).
2. **One-time OAuth (`auth_youtube.py`):** Save Desktop OAuth `client_secret.json` to `.credentials/`, install `assets/youtube/requirements.txt`, and run `auth_youtube.py --creds-dir .credentials --no-browser` (select the **Brand Account / channel** on Google's chooser so `channels.list(mine=True)` returns your channel ID).
3. **Headless Drafts & Banner (`upload_youtube.py`):** Upload `<slug>.mp4`, `thumbnail.png`, `subtitles_en.srt`, tags, chapters, and `banner.png` cleanly via OAuth as `private` drafts ready for final review in Studio.
