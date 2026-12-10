---
name: yt-explainer
description: Create informative YouTube explainer videos in any Lemo-Opuscar style using our channel's production pipeline. Use when the user asks to create a new channel video, YouTube explainer, or episode from a topic, script, or link with pre-render fact checking, locked af_heart narration, storyboard review, and matching WHY-hook thumbnails.
---

# YouTube Explainer Studio (`yt-explainer`)

Produce repeatable, deterministic, fact-checked YouTube explainer videos in **any Lemo-Opuscar style** by layering our channel's production guardrails and starter pipeline (`assets/template/`) onto **Lemo-Opuscar** (`~/lemo-opuscar`).

## Authority & Compatibility

- **Lemo-Opuscar owns style, directing, and rendering.** Always read and follow `~/lemo-opuscar/AGENTS.md`, `DIRECTOR.md`, `TECHNIQUE.md`, and the chosen style's `styles/<slug>/STYLE.md`.
- **Style choice belongs to the topic + Lemo-Opuscar:** Recommend or choose whichever of Lemo-Opuscar's styles fits the topic best (e.g., `blueprint`, `iso-infographic`, `teardown`, `swiss-motion`, `pictogram-motion`, `chalkboard`, `dark-keynote`, `satellite-briefing`, `watercolor`, etc.) — or ask the user per `AGENTS.md` if no style is obvious. *(Note: `swiss_ui.js` in `assets/template/` is only an optional helper if you choose a 2D grid style; replace or build `film.js` cleanly for whatever `STYLE.md` you select.)*
- **Channel defaults** apply across all styles unless the user overrides them:
  1. **Narrator voice (locked default):** Always use Kokoro **`af_heart`** (`speed: 1.0`) — never substitute `af_sarah`, `af_bella`, or another narrator unless the user explicitly requests a different voice.
  2. **Clean frame preference:** Avoid decorative top-right chapter/bar counters unless `STYLE.md` specifically requires HUD telemetry there.
  3. **Myth framing:** When busting a popular myth, state and show the myth **first**, then cut/transition to reveal the true fact.
  4. **Year precision:** Never mix program launch years with first-flight/release years without explicit labels (`LAUNCHED 2006` vs `1963`).
  5. **Thumbnail:** Auto-generate a matching **`WHY`-hook thumbnail** (`?thumb=1` → `thumbnail.jpg` 1920×1080 + `thumbnail.png` 1280×720) rendered in the episode's chosen Lemo-Opuscar style and palette.
  6. **Format:** `1920×1080` (`16:9`) by default. For a YouTube Short, design a separate `1080×1920` (`--size 1080x1920`) vertical layout rather than cropping `16:9`.

---

## 6-Step Episode Workflow

1. **Setup & Spawn Episode:**
   - Run `sh plugin/skills/lemo-opuscar/scripts/setup.sh` from `~/lemo-opuscar` (and install any style-specific `deps` if needed).
   - Spawn a new episode directory from the bundled template:
     ```sh
     sh "<skill-dir>/assets/template/new_episode.sh" <episode-slug> "<target-parent-dir>"
     ```
     *(Omit `<target-parent-dir>` when already in your desired workspace/projects directory; pass your scratch/projects folder if no workspace is active.)*

2. **Fact-Check First (`FACTS.md`):**
   - Verify **every** claim, date, count, completeness check (don't omit outliers), and popular myth *before* writing narration. Record sources in `FACTS.md`.

3. **Treatment First (`TREATMENT.md`):**
   - Select the Lemo-Opuscar style (`styles/<slug>/STYLE.md`) and complete all 8 `DIRECTOR.md` §4 sections (3 candidate structures + choice, logline & arc, grammar-only benchmark, shot list, second-by-second beat sheet, cue map, sound design table with `>= 2` silences, subtitle/title design) **before** opening `DEMO.md` or writing `film.js`.
   - Keep `STYLE.md` invariants intact while inventing a structure, opening, signature shot, score, and ending tailored to the topic.

4. **Voice & Timeline Sync (`lines.json` → `timeline.js`):**
   - Keep `"voice": "af_heart"` and `"speed": 1.0`. Spell out numbers in `text` and add `"asr"` overrides for acronyms/years/codes.
   - Run `./build.sh voice` (`0` Whisper `asr_check.py` mismatches required).
   - Update `t0`, `dur`, and `holdEnd` in `timeline.js` from `out/voices/dur.json` (`holdEnd >= max(1.8, dur + 0.6)`).

5. **Storyboard Review Gate (Mandatory Pause):**
   - Implement `film.js` (and `?thumb=1` thumbnail) in the chosen `STYLE.md` grammar and run:
     ```sh
     ./build.sh storyboard
     ```
   - Visually inspect `storyboard_sheet.jpg` (`readcheck.mjs` must pass 100%) and **present it to the user for approval** before rendering the full video.

6. **Full Build & QA:**
   - Once approved, run with the `FPS` and `GRAIN` matching your chosen `STYLE.md`:
     ```sh
     FPS=24 GRAIN=0 POSTER_T=<keyframe-sec> ./build.sh
     ```
   - Visually inspect `thumbnail.jpg` and key action frames (`still.mjs --range` + `sheet.py` at `0.2 s` around cuts).
   - Confirm `-14 LUFS`, `0` black frames (`blackdetect`), no LemoLab sign-off, and hand back `<slug>.mp4`, `poster.jpg`, `thumbnail.jpg`, `thumbnail.png`, `subtitles_en.srt`, `FACTS.md`, `TREATMENT.md`, and `CREDITS`.
