---
name: yt-explainer
description: Create and publish informative YouTube explainer videos in any Lemo-Opuscar style using our channel's production pipeline. Use when the user asks to create a new channel video, YouTube explainer, or episode from a topic, script, or link (with pre-render fact checking, locked af_heart narration, storyboard review, and WHY-hook thumbnails), or upload/manage finished episodes, thumbnails, captions, and banners on YouTube via OAuth Data API v3.
---

# YouTube Explainer Studio (`yt-explainer`)

Produce repeatable, deterministic, fact-checked YouTube explainer videos in **any Lemo-Opuscar style** by layering our channel's production guardrails and starter pipeline (`assets/template/`) onto **Lemo-Opuscar** (`~/lemo-opuscar`).

## Authority & Compatibility

- **Lemo-Opuscar owns style, directing, and rendering.** Always read and follow `~/lemo-opuscar/AGENTS.md`, `DIRECTOR.md`, `TECHNIQUE.md`, and the chosen style's `styles/<slug>/STYLE.md`.
- **Style choice belongs to the topic + Lemo-Opuscar:** Recommend or choose whichever of Lemo-Opuscar's styles fits the topic best (e.g., `blueprint`, `iso-infographic`, `teardown`, `swiss-motion`, `pictogram-motion`, `chalkboard`, `dark-keynote`, `satellite-briefing`, `watercolor`, etc.). If the prompt leaves style open, pull 2 candidate `STYLE.md` demos/posters side-by-side so the user can pick cleanly. *(Note: `swiss_ui.js` in `assets/template/` is only an optional helper if you choose a 2D grid style; replace or build `film.js` cleanly for whatever `STYLE.md` you select.)*
- **Channel defaults** apply across all styles unless the user overrides them:
  1. **Narrator voice (locked default):** Always use Kokoro **`af_heart`** (`speed: 1.0`) — never substitute `af_sarah`, `af_bella`, or another narrator unless the user explicitly requests a different voice.
  2. **Clean frame preference:** Avoid decorative top-right chapter/bar counters unless `STYLE.md` specifically requires HUD telemetry there.
  3. **Myth framing:** When busting a popular myth, state and show the myth **first**, then cut/transition to reveal the true fact. Always define any baseline unit/assumption early and **explicitly state what the term/system actually *is***—never spend an explainer only saying what it *isn't*.
  4. **Year precision:** Never mix program launch years with first-flight/release years without explicit labels (`LAUNCHED 2006` vs `1963`).
  5. **Thumbnail:** Auto-generate a matching thumbnail (`?thumb=1` → `thumbnail.jpg` 1920×1080 + `thumbnail.png` 1280×720) rendered in the episode's chosen Lemo-Opuscar style and palette. If a muted style (e.g., `colored-pencil`) looks too subtle in dark feeds, keep the episode's visual world/palette while borrowing bold high-contrast title/typography layouts from proven channel thumbnails. Offer **2–3 thumbnail headline candidates** upfront (pairing a **`WHY`-hook** or curiosity **question** thumbnail paired with an explanatory video title, alongside a clear **whole-video summary headline** such as `WHAT YOUR CARD NUMBER MEANS`), always include the concrete **subject noun** (`CHIPS`, `PAPER`, `CARD`) rather than standalone shorthand (`3NM`, `A4`), keep high bright-vs-dark contrast for dark-mode feeds, pair recognizable subject visuals/maps with short bold mobile-legible typography, and avoid merely duplicating the video title word-for-word.
  6. **Format:** `1920×1080` (`16:9`) by default. For a YouTube Short (`<= 2 min`), build a fresh `1080×1920` (`--size 1080x1920`) vertical cut rather than cropping `16:9` (see Shorts workflow below).

---

## Narrative, Visual & Long-Form Lessons Learned

### End-to-End Mechanics & Accessible Explanations
- **Never skip the core translation bridge:** When explaining how a system or code works, explicitly trace the full path with a concrete worked example (`input -> representation/rule -> decoded output`, e.g., *stripes -> unit blocks -> digit*, or *QR modules -> bytes -> URL*).
- **Analogy before jargon:** Lead with an everyday physical problem and intuitive metaphor (e.g., *Fast vs. Slow Swipe → built-in 1-unit ruler → 7-square parking spot*) before introducing formal terms or math. Explain culturally specific props inline (never say `"2×4"` without *"plank of wood sold as two inches by four"*), keep subject referents explicit, name the specific physical mechanism when adjacent phenomena look similar (e.g., `short-channel leakage` vs. `quantum tunneling`), and keep the analogy setup **`<= 7–10 s`** (`~2` tight lines) before entering the core topic.
- **Realistic parts vs. abstract markers:** Never place an abstract solid shape (e.g., a colored block) next to real hardware where viewers can mistake it for a physical component—show realistic hardware/magnifiers instead, and reserve one accent color strictly for one visual meaning (e.g., red = marketing label, white = measured size).
- **Mixed-style visual unity:** When pairing `teardown` hardware shots with diagram explanations, keep both on the dark `teardown` background rather than jarring dark-vs-light cuts.
- **Plan-first on complex rewrites:** When simplifying or restructuring an already-rendered section after user review, present a concise beat-by-beat rewrite plan for approval *before* editing narration/code or re-rendering.

### Style-Matched Custom Illustrations (Beyond Pure Shapes & Text)
- For visual richness (especially in `3+` or `8+` min episodes), generate custom editorial illustrations (`image-generator`) with prompts explicitly matched to the chosen `STYLE.md` palette and ink aesthetic—never paste generic stock photos—and visually inspect every image before use.
- **External real-photo / microscopy experiments:** When explicitly asked to test real photography or electron-microscope scans inside a stylized Lemo-Opuscar cut, keep the working procedural version untouched in its own folder and render a **small frame strip** for approval before rebuilding full chapters; when downloading open-license Wikimedia assets, fetch the full-resolution original file rather than arbitrary `/thumb/.../<N>px` URLs (Wikimedia returns `HTTP 400`).
- Place images inside the episode's (or each chapter's) local `assets/` directory and preload them before setting `window.READY = true`. *(Because `serve.mjs` sandboxes `/@film/` to `$HERE`, browser fetches cannot escape above the episode/chapter folder.)*

### Long-Form Pacing, Multi-Chapter & Shortening Rules
- **Right-size length at `TREATMENT.md` stage:** Confirm up front whether the topic fits a tight **`4–5 min`** cut or an **`8:30–9:15`** raw script (`8+ min` mid-roll ad target; gives headroom so trimming dead air never drops below `8:00`). Keep cold-open hooks/gags brisk (`<= 8–10 s` after narration starts), and never drop complete key-fact sets (e.g., all digits `0–9`) when trimming padding.
- Split `> 3–8+ min` explainers into modular `90–120 s` chapters (`ch01/`, `ch02/`, …) under a root episode folder so later fixes only re-render the affected chapter:
  - Eliminate inter-chapter dead patches: start chapter narration promptly (`t0 ≈ 0.4 s` after intro cut), keep inter-line pauses tight (`0.3–0.45 s`), trim trailing holds after the final subtitle `holdEnd` to `0.4–0.6 s`, and reserve explicit dramatic silences for brief `0.6–0.8 s` beats.
  - Python audio mixing helpers (`mix_core.py`) can be shared across chapters via `../shared/`.
  - Browser JS modules and `assets/` images/region textures must live inside each `chXX/` folder (`serve.mjs` constraint; use `ln -f` or `cp` per chapter).
  - Generate a unified **master storyboard sheet** (2–3 hero stills per chapter across all parts) for user approval before rendering full chapters.
  - Stitch finished chapters with bundled `assets/template/concat_chapters.sh` and merge captions with `assets/template/merge_srt.py` (uses `ffprobe` per-chapter MP4 durations so master `subtitles_en.srt` stays sample-accurate). For heavy 3D renders exceeding `200 MB`, use `assets/template/split_parts.sh` to create lossless `< 200 MB` chapter-boundary preview copies without touching the master MP4.
- **Shortening an existing video without re-animating:** If asked to cut a finished build shorter (e.g., `8:27 -> 4–5 min`), propose the cut table first, then remap timestamps non-destructively via an EDL layer (`make_edl.py`) instead of re-animating—keeping `dur.json` built from the full `lines.json` and **re-running `readcheck.mjs`** so trimmed stretches don't cut text holds below `chars/15 + 1.5 s`.
- **Style variants & context hygiene:** When producing the same script in multiple Lemo-Opuscar styles, build **one style per session** (`/compact` or start a new session between styles), copy `FACTS.md` and `out/voices/` (`dur.json` + `.wav`s) directly instead of re-synthesizing, and **never skip storyboard/`readcheck`/MP4 QA checks** to save tokens.

### Vertical YouTube Shorts / Reels (`9:16`, `1080×1920`, `<= 2 min`)
- **Co-select highlights first:** Present a numbered, second-budgeted list of every point covered in the long episode so the user chooses which beats belong in the Short.
- **Write a fresh cohesive script:** Rewrite and re-pace transitions so it plays as one complete story (never rough-stitch long-form clips), re-layout visuals natively at `1080×1920`, time picture beats to Whisper word timestamps (`words.json`), enforce `>= 0.7 s` subtitle gaps, and keep every caption inside HyperFrames' Shorts safe area: lowest ink **`y <= 1248`**, `x 48–888` (centred on `x = 540` that is `<= 696 px` wide; centred on `x = 468`, `<= 840 px`). This replaces the earlier `y ≈ 1530` rule. The picture still fills the whole frame; only text stays out of the bottom third. Prove it with `safe_area_check.mjs` (see **Helper Tools**) at the storyboard gate.
- **Phone preview & Instagram companion handoff (optional):** When user review or Reel cross-posting is requested, offer a compressed `<= 28 MB` `720p` preview (`< 30 MB` attachment cap), reveal the `1080×1920` Short + `thumbnail_short.jpg` in Finder (`open -R`) for AirDrop when asked, and generate a ready-to-post Instagram Reel caption + `5` relevant hashtags.

### Motion Density, Framing & Video-Stream QA (`blackdetect`, `freezedetect`, `readcheck`)
- **Recognizable framing:** Pull back far enough for **country- or continent-scale recognition** with glowing polygon/border highlights—never zoom so tight into terrain or borders that viewers lose geographic orientation. Guard `180°` Date Line unwrapping cleanly in Pacific views.
- **Keep screen activity continuous across all styles:** Even in `3D Map Explainer`, `dark-keynote`, or atmospheric styles, pair slow camera moves with **large high-contrast HUD overlays, comparison bars, clocks, and kinetic motion-graphics entrances** (spring overshoot pop-ins, sliding cards/accent rules, sweeping clocks, extending map pins)—avoid empty screens or static camera holds.
- **Style-specific render guards:**
  - *Clean no-grain styles (`GRAIN=0`, e.g., `dark-keynote`):* Add a subtle continuous camera drift or push-in so `freezedetect` doesn't flag `4–6 s` static holds.
  - *Dark-background styles (`dark-keynote`) & chapter fades:* Lift stage ambient glow above `#050507` and never dip transitions to pure `#000`, and check globe sun angles on dark ocean hemispheres so `blackdetect` stays `0`.
  - *Overshoot / `back` easing (`midcentury-toon`):* Keep text boxes **`>= 60 px` inset** from all frame edges so pop-in overshoot doesn't swing text outside the viewport and fail `readcheck.mjs` (`never fully visible`).
- **Evaluate the final rendered MP4, not just pre-render stills:** In addition to `blackdetect`, `freezedetect`, and `-14 LUFS`, run `ffmpeg silencedetect=n=-45dB:d=1.2` plus a sampled frame-diff static-patch audit (`MAD` over `0.5 s` windows every `10 s` + extracted motion strips) on the final H.264 stream.

### Kokoro `af_heart` + Whisper (`asr_check.py`) Guardrails
- **Avoid homophones** in spoken `text` (`deli`→*Delhi*, `parities`→*parodies*, `their`→*they're*, `It still`→*It's still*, `capital`→*Capitol*, `won` vs `one` in `22 to 1`, `a four` vs `before` as in `type a four`→`type before`, `solved this` vs `solve this`).
- **Technical compounds, proper nouns, times & ordinals:** Terms like `photodiode`, `Denso Wave`, `Reed-Solomon`, `GS1`, `UTC`, rare geographical/person names (`Diomede`, `Sandford`, `Gaurishankar`, `Kotchen`, `Luhn`→`"asr": "Loon"`, `Marea`→`"asr": "Maria"`), ordinals (`18th`/`30th`/`31st`), `a.m.`, `World War One`, and repeated digit strings (`1 to 1 to 3 to 1 to 1`) frequently trigger Whisper diffs. Use clear spoken phrasing and add `"asr"` overrides in `lines.json` whenever standard orthography or codes differ from natural pronunciation.

---

## 6-Step Episode Workflow

1. **Setup & Spawn Episode:**
   - Run `sh plugin/skills/lemo-opuscar/scripts/setup.sh` from `~/lemo-opuscar` (and install any style-specific `deps` if needed).
   - **Python environment hygiene:** Run `~/lemo-opuscar/.venv/bin/python` for contact-sheet / `PIL` scripts (bare `python3` lacks Pillow), and do not pass `-q` to `python3 -m venv` (unsupported on Python `3.15`).
   - Spawn a new episode (or chapter) directory from the bundled template:
     ```sh
     sh "<skill-dir>/assets/template/new_episode.sh" <episode-slug> "<target-parent-dir>"
     ```
     *(Omit `<target-parent-dir>` when already in your desired workspace/projects directory; pass your scratch/projects folder if no workspace is active. For `8+ min` multi-chapter episodes, also copy `concat_chapters.sh`, `merge_srt.py`, and `split_parts.sh` to the root series folder.)*

2. **Fact-Check First (`FACTS.md`):**
   - Verify **every** claim, date, count, completeness check (don't omit outliers), popular myth, and concrete decoding step *before* writing narration. Record sources in `FACTS.md`.

3. **Treatment First (`TREATMENT.md`):**
   - Select the Lemo-Opuscar style (`styles/<slug>/STYLE.md`) and complete all 8 `DIRECTOR.md` §4 sections (3 candidate structures + choice, logline & arc, grammar-only benchmark, shot list, second-by-second beat sheet, cue map, sound design table with `>= 2` silences, subtitle/title design) **before** opening `DEMO.md` or writing `film.js`.
   - Keep `STYLE.md` invariants intact while inventing a structure, opening, signature shot, score, and ending tailored to the topic.

4. **Voice & Timeline Sync (`lines.json` → `timeline.js`):**
   - Keep `"voice": "af_heart"` and `"speed": 1.0`. Spell out numbers in `text` and add `"asr"` overrides for acronyms/years/codes/proper nouns.
   - Run `./build.sh voice` (`0` Whisper `asr_check.py` mismatches required).
   - Update `t0`, `dur`, and `holdEnd` in `timeline.js` from `out/voices/dur.json` (`holdEnd >= max(1.8, dur + 0.6)`).

5. **Storyboard Review Gate (Mandatory Pause):**
   - Implement `film.js` (and `?thumb=1` thumbnail) in the chosen `STYLE.md` grammar and run:
     ```sh
     ./build.sh storyboard
     ```
   - For a Short, also run `safe_area_check.mjs` (0 captions too low) before showing the storyboard.
   - Visually inspect `storyboard_sheet.jpg` (or the unified master sheet for multi-chapter builds; `readcheck.mjs` must pass 100%) and **present it to the user for approval** before rendering the full video.

6. **Full Build & QA:**
   - Once approved, run with the `FPS` and `GRAIN` matching your chosen `STYLE.md`:
     ```sh
     FPS=24 GRAIN=0 POSTER_T=<keyframe-sec> ./build.sh
     ```
   - For multi-chapter episodes, render each chapter, concatenate via `concat_chapters.sh` (includes `silencedetect`), run `merge_srt.py`, confirm runtime stays `> 8:00` if targeting mid-roll eligibility, and run `blackdetect` + `split_parts.sh` (if `> 200 MB` remote preview copies are needed) on the combined master MP4.
   - Visually inspect `thumbnail.jpg` and key action frames (`still.mjs --range` + `sheet.py` at `0.2 s` around cuts, plus rendered MP4 motion strips / static-patch check).
   - Run `preupload_check.py` on the finished MP4 (with `--film` for a Short); it must end in `OK to upload`.
   - Confirm `-14 LUFS`, `0` black frames (`blackdetect`), no unintended `> 1.2 s` silences, no LemoLab sign-off, and hand back `<slug>.mp4`, `poster.jpg`, `thumbnail.jpg`, `thumbnail.png`, `subtitles_en.srt`, `FACTS.md`, `TREATMENT.md`, and `CREDITS`.

---

## Helper Tools (`assets/tools/`): Safe Area, Map/Caption Blocks, Export Checks, Reference Breakdown

Lemo-Opuscar stays the renderer of every film. These helpers check its output or supply an optional insert. They are installed once, outside the plugin, in `~/.local/share/yt-explainer-tools` (`sh "<skill-dir>/assets/tools/setup_tools.sh"`; HyperFrames 0.10.82 and ffmpeg-skill 5.6.7, pinned). All run locally: no key, no HeyGen sign-in, never `hyperframes cloud`, `share`, `publish`, `auth` or `media-use`. If the supply-chain firewall blocks an install, show the user its findings and let them decide; never bypass it.

1. **Caption safe area (every Short, at the storyboard gate and again after the final render):**
   ```sh
   node "<skill-dir>/assets/tools/safe_area_check.mjs" <folder with index.html> [--zone shorts|reels|tiktok] [--all]
   ```
   Reads the film's source, not the MP4 (so run it on the version you rendered), measures the captions it draws, and lets HyperFrames' `check --safe-zone` judge them. Bottom edge = `FAIL`; sides and top = `WARN` (`--strict` fails those too). A `NOTE` about width means: re-wrap the lines, don't only move them up. Exit `2` / `NOT CHECKED` is **not** a pass: it happens when captions are not canvas text (e.g. pencil strokes in ep09), and then the film must expose `window.CAPTIONS = t => [{text, x0, y0, x1, y1}]`. The limits come from Google's Shorts *ad* spec, so they are conservative.
2. **Export checks (every video, before upload):**
   ```sh
   python3 "<skill-dir>/assets/tools/preupload_check.py" <slug>.mp4 --captions subtitles_en.srt [--film <Short's film folder>]
   ```
   Stops on loudness outside `-14 ± 2 LUFS`, peak over `-1 dBTP`, a missing or silent audio track, a Short over `180 s`, a wrong frame size, or subtitles that outlast the video. It adds to the QA in step 6 (`blackdetect`, `freezedetect`, motion strips), it does not replace it. `upload_youtube.py --video` runs it by itself and refuses to upload on a `FAIL`; use `--skip-export-checks` only when the user says so. A `colour` warning (`bt470bg`) is Lemo's default tagging; render new films with `LEMO_COLOR=bt709` to clear it. `dropouts` / `frame_timing` warnings on a joined film: listen and look at the times given.
3. **HyperFrames map and caption blocks (optional inserts, only when they suit the chosen `STYLE.md`):**
   ```sh
   H="<skill-dir>/assets/tools/hf_block.py"
   python3 "$H" list                                  # 8 maps, 17 caption looks
   python3 "$H" add world-map caption-pill-karaoke --dir <episode>/hf
   python3 "$H" captions caption-pill-karaoke --dir <episode>/hf --film <film folder>   # our narration and timing, 1080x1920, inside the safe area
   python3 "$H" check caption-pill-karaoke --dir <episode>/hf
   python3 "$H" frames caption-pill-karaoke --dir <episode>/hf --fps 24
   python3 "$H" overlay <film>/out/video.mp4 <episode>/hf/frames/caption-pill-karaoke --out <film>/out/video_hf.mp4 [--at SECONDS]
   ```
   Then give `video_hf.mp4` to `mux.sh` in place of `video.mp4`.
   - **Maps ship with demo data** (e.g. GDP figures): replace data, title and source line in the block's HTML and record them in `FACTS.md` before rendering. They are `1920×1080`; for a Short lay the map out again, don't crop it.
   - **Captions:** turn the film's own captions off first, or both show. These 11 fill automatically and passed the Shorts check with ep11's narration: `clip-wipe`, `emoji-pop`, `glitch-rgb`, `gradient-fill`, `highlight`, `matrix-decode`, `neon-accent`, `neon-glow`, `particle-burst`, `pill-karaoke`, `weight-shift`. `kinetic-slam` and `texture` ran past the right edge; `blend-difference`, `camera-follow`, `editorial-emphasis` and `parallax-layers` must be edited by hand.
   - `safe_area_check.mjs` sees only captions the Lemo film draws; for a block use `hf_block.py check`.
4. **Reference breakdown with rea-video (optional, for studying someone else's video):**
   ```sh
   sh "<skill-dir>/assets/tools/breakdown.sh" reference.mp4 <episode>/reference     # then read VIDEO.md in that folder
   ```
   Shots, cuts, pacing, on-screen text and sound, tools-only: no vision model, no keys, network blocked by a sandbox. It is a separate program (`setup_tools.sh rea`), never copied into this plugin. Use it for structure and pacing, never to reuse footage, music or likeness. **Status 2026-12-30: not installed and not yet tested**; its install is blocked by a Medium Pillow advisory (`GHSA-rr9w-vmjp-9cg9`) and the user chose to wait for a fixed Pillow. Skip the step until then.

---

## YouTube Content Management & Publishing (Verified Production Split)

When publishing or managing a channel on YouTube, use the verified **Browser Studio (one-time setup) + Headless Data API v3 (`assets/youtube/`)** split:

### 1. Browser vs. API Capability Matrix
- **Browser UI (`youtube.com` / `studio.youtube.com`) — for one-time & UI-only actions:**
  - Creating the channel (`youtube.com/create_channel` — Data API v3 has no channel-creation endpoint).
  - Enabling **Intermediate features** (phone verification in *Settings → Channel → Feature eligibility* — required before custom thumbnails work) and optional **Advanced features**.
  - Editing channel description, keywords, publishing private drafts live, or setting a Short's **"Related video"** link (YouTube Data API v3 has no field for Shorts' related video picker).
  - Uploading the **channel profile avatar (`avatar.png`)** — YouTube’s public Data API v3 has no avatar upload endpoint.
  - *Important Browser Sandbox Limit:* Automated browser `setInputFiles` / `upload_file` on `studio.youtube.com` is blocked (`NAVIGATION_NEEDS_PERMISSION` on Google auth context). **Do not waste turns attempting browser file uploads on YouTube Studio** — use Data API v3 below for videos, thumbnails, captions, and banners, and upload the avatar manually once in Studio.
- **Headless YouTube Data API v3 (`assets/youtube/`) — for repeatable publishing:**
  - Resumable MP4 draft uploads (`privacyStatus: "private"` by default, `selfDeclaredMadeForKids: false`).
  - Custom thumbnails (`thumbnails.set`), English `.srt` captions (`captions.insert`), titles, chapters in description, and tags.
  - Channel banner upload & binding (`channelBanners.insert` + `channels.update`).

### 2. One-Time OAuth Setup (`assets/youtube/auth_youtube.py`)
1. In Google Cloud Console, enable **YouTube Data API v3**, add the channel-owner Google account under **OAuth consent screen → Test users**, and download Desktop OAuth JSON to `.credentials/client_secret.json` (`chmod 600`; keep `.credentials/` gitignored).
2. Install dependencies into a local `.venv`:
   ```sh
   python3 -m pip install -r "<skill-dir>/assets/youtube/requirements.txt"
   ```
3. Run OAuth with account/channel chooser forced and immediate verification:
   ```sh
   python "<skill-dir>/assets/youtube/auth_youtube.py" --creds-dir .credentials --no-browser
   ```
   - **Brand Account gotcha:** Open the printed URL in the *exact* browser profile signed into the channel owner account and select the **YouTube Brand Account / channel** (not the empty personal Google profile), otherwise `channels.list(mine=True)` returns `totalResults: 0`.

### 3. Headless Uploads & Banner Updates (`assets/youtube/upload_youtube.py`)
- **Upload a video draft + thumbnail + `.srt` captions:**
  ```sh
  python "<skill-dir>/assets/youtube/upload_youtube.py" \
    --creds-dir .credentials \
    --expected-channel-id <UC...> \
    --video <slug>.mp4 \
    --title "<Title>" \
    --description-file <desc.txt> \
    --tags "tag1,tag2,..." \
    --thumbnail thumbnail.png \
    --captions subtitles_en.srt \
    --privacy private
  ```
  The export checks run first and stop the upload on a `FAIL` (for a Short add `--film <film folder>` to include caption position).
- **Shorts thumbnail timing (`shortsAspectRatio`):** Per YouTube's `thumbnails.set` API spec, for Shorts (`9:16`) you must call `thumbnails.set` **only after** `processingDetails.processingStatus` reaches `succeeded`, otherwise `shortsAspectRatio` (`sardefault.jpg`) is omitted. `upload_youtube.py` automatically polls for processing completion before attaching `--thumbnail` (adjust with `--thumbnail-wait-timeout`, or re-apply to an existing video via `--video-id <ID> --thumbnail thumbnail_short.jpg`).
- **Update channel banner safely:** Pass `--banner banner.png`. The helper copies `brandingSettings.channel` into `channels.update(part="brandingSettings")` so existing channel keywords/metadata are never wiped.
- **`madeForKids` & `notifySubscribers` expectations:** Keep general-audience educational explainers `madeForKids: false` unless children are the dedicated primary audience (`madeForKids: true` disables comments, notifications, miniplayer, and recommendation reach). Note also that `--notify-subscribers` applies only at initial `videos.insert` time—uploading `private` first and publishing later via Studio or API cannot retroactively push subscriber notifications.
- **Tag indexing quirk & visibility:** `videos.list` may report `0` tags for a few seconds immediately after `videos.insert` before tags populate; also note that unverified Google Cloud OAuth apps keep API uploads `private` until audited or manually published in Studio.
- **Post-publish comment triage:** When reviewing technical viewer comments, check `FACTS.md` and `SCRIPT.md` first before judging—draft an accurate reply, pin a short clarification if viewers share a common misreading, and log genuine spin-off ideas to the episode backlog instead of knee-jerk re-rendering.
