---
name: yt-explainer
description: Create informative YouTube explainer videos using our channel's Swiss Motion Graphics template layered on top of Lemo-Opuscar. Use when the user asks to create a new channel video, YouTube explainer, or episode from a topic, script, or link with locked af_heart narration, pre-render fact checking, storyboard review, and matching WHY-hook thumbnails.
---

# YouTube Explainer Studio (`yt-explainer`)

Produce repeatable, deterministic, fact-checked YouTube explainer videos by layering our channel template (`assets/template/` inside this skill directory) onto **Lemo-Opuscar** (`~/lemo-opuscar`).

## Authority & Compatibility

- **Lemo-Opuscar governs the creative & rendering pipeline.** Always read and follow `~/lemo-opuscar/AGENTS.md`, `DIRECTOR.md`, and `TECHNIQUE.md`.
- **Channel defaults** below apply on top unless the user overrides them:
  1. **Narrator voice (locked default):** Always use Kokoro **`af_heart`** (`speed: 1.0`) — never substitute `af_sarah`, `af_bella`, or another narrator unless the user explicitly requests a different voice.
  2. **Visual default:** `swiss-motion` (`#F2F0EA` paper, `#FFFFFF` card, `#111111` ink, `#FF5A00` signal, self-hosted `Inter` OFL), **with no top-right chapter/bar counter**. Switch styles only if the topic clearly calls for another Lemo-Opuscar style (e.g., `blueprint`, `pictogram-motion`, `iso-infographic`).
  3. **Myth framing:** When busting a popular myth, state and show the myth **first**, then slice/cut to reveal the true fact.
  4. **Year precision:** Never mix program launch years with first-flight/release years without explicit labels (`LAUNCHED 2006` vs `1963`).
  5. **Thumbnail:** Auto-generate matching `WHY`-hook thumbnails (`?thumb=1` → `thumbnail.jpg` 1920×1080 + `thumbnail.png` 1280×720).
  6. **Format:** `1920×1080` (`16:9`) by default. For a YouTube Short, design a separate `1080×1920` (`--size 1080x1920`) vertical layout rather than cropping `16:9`.

---

## 6-Step Episode Workflow

1. **Setup & Spawn Episode:**
   - Run `sh plugin/skills/lemo-opuscar/scripts/setup.sh` from `~/lemo-opuscar`.
   - Spawn a new episode directory from the bundled template (`<skill-dir>/assets/template/new_episode.sh`):
     ```sh
     sh "<skill-dir>/assets/template/new_episode.sh" <episode-slug> "<target-parent-dir>"
     ```
     *(Omit `<target-parent-dir>` when already in your desired workspace/projects directory; pass your scratch/projects folder if no workspace is active.)*

2. **Fact-Check First (`FACTS.md`):**
   - Verify **every** claim, date, count, completeness check (don't omit outliers like Boeing `717`), and popular myth *before* writing narration. Record sources in `FACTS.md`.

3. **Treatment First (`TREATMENT.md`):**
   - Complete all 8 `DIRECTOR.md` §4 sections (3 candidate structures + choice, logline & arc, grammar-only benchmark, shot list, second-by-second beat sheet, 120 BPM cue map, sound design table with `>= 2` silences, subtitle/title design) **before** opening `DEMO.md` or writing `film.js`.
   - Vary the structure, opening, and ending from previous episodes rather than cloning the starter `film.js` layout.

4. **Voice & Timeline Sync (`lines.json` → `timeline.js`):**
   - Keep `"voice": "af_heart"` and `"speed": 1.0`. Spell out numbers in `text` and add `"asr"` overrides for acronyms/years/codes.
   - Run `./build.sh voice` (`0` Whisper `asr_check.py` mismatches required).
   - Update `t0`, `dur`, and `holdEnd` in `timeline.js` from `out/voices/dur.json` (`holdEnd >= max(1.8, dur + 0.6)`, aligned to `0.5 s` beats).

5. **Storyboard Review Gate (Mandatory Pause):**
   - Author `film.js` (reusing helpers from `swiss_ui.js` and `ease.js`) and run:
     ```sh
     ./build.sh storyboard
     ```
   - Visually inspect `storyboard_sheet.jpg` (`readcheck.mjs` must pass 100%) and **present it to the user for approval** before rendering the full video.

6. **Full Build & QA:**
   - Once approved, run:
     ```sh
     POSTER_T=<keyframe-sec> ./build.sh
     ```
   - Visually inspect `thumbnail.jpg` and key action frames (`still.mjs --range` + `sheet.py` at `0.2 s` around cuts).
   - Confirm `-14 LUFS`, `0` black frames (`blackdetect`), no LemoLab sign-off, and hand back `<slug>.mp4`, `poster.jpg`, `thumbnail.jpg`, `thumbnail.png`, `subtitles_en.srt`, `FACTS.md`, `TREATMENT.md`, and `CREDITS`.
