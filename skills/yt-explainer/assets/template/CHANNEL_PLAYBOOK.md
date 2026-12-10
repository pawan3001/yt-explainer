# YouTube Explainer Channel Playbook (`yt-explainer-template`)

This template pairs **Lemo-Opuscar** (`AGENTS.md`, `DIRECTOR.md`, `TECHNIQUE.md`) with our channel's lessons learned so each new video is accurate, distinctive, and finishes in minimal iterations.

**Authority order:**
1. **Lemo-Opuscar rules always govern** the creative & technical pipeline (`setup.sh`, `FACTS.md`, `TREATMENT.md` before demo/code, varied structures/openings/endings per episode, `core/` tools, `-14 LUFS`, and `DIRECTOR.md` §11 delivery checks).
2. **Channel defaults below** supply repeatable visual/audio preferences without locking you out of other Lemo-Opuscar styles or structures when a topic calls for them.

---

## Channel Preferences & Lessons Learned

- **Style authority:** Let **Lemo-Opuscar** pick or recommend whichever of its 99 styles fits the topic best (`swiss-motion`, `blueprint`, `iso-infographic`, `teardown`, `pictogram-motion`, `chalkboard`, `dark-keynote`, `satellite-briefing`, etc.) and follow that style's `STYLE.md` (`FPS`, `GRAIN`, palette, camera, sound palette). *(Note: `swiss_ui.js` in this folder is just an optional starter helper if you pick a 2D grid style; replace or rewrite `film.js` for any other style.)*
- **Clean frame preference:** Avoid decorative top-right chapter/bar counters unless `STYLE.md` requires HUD telemetry there.
- **Channel Narrator Voice (locked default):** Always use Kokoro **`af_heart`** (`speed: 1.0`) — the exact voice used in the airplane video — **unless explicitly asked to use another voice** (do not substitute `af_sarah`, `af_bella`, or another narrator on your own; only set `TTS_MODE=edge` if explicitly requested). Always pass `asr_check.py` with **0 mismatches** before locking `timeline.js`.
- **Fact-check & myth framing (learned from Episode 1):**
  - Fill out [FACTS.md](FACTS.md) *before* scripting: verify every year, slot count (check for outliers like Boeing `717`), and technical code.
  - Never mix program launch years with first-flight/release years without explicit labels (`LAUNCHED 2006` vs `1963`).
  - When busting a myth, introduce the myth **first** in both voiceover and visuals, then slice/cut to the true fact.
- **Timeline sync rule:** Run `./build.sh voice` first so `out/voices/dur.json` gives real spoken durations, update `timeline.js` from those exact durations, then run `./build.sh storyboard` and `./build.sh`. `build.sh` automatically checks that `timeline.js` matches `dur.json` and that every subtitle holds `>= max(1.8s, dur + 0.6s)`.
- **Thumbnail:** Auto-generated via `?thumb=1` (`drawWhyThumbnail` in `swiss_ui.js`) using a **`WHY`-hook** headline and matching video theme (`thumbnail.jpg` 1920×1080 + `thumbnail.png` 1280×720).
- **Format:** `1920×1080` (`16:9`) for standard YouTube. For a YouTube Short, create a separate `1080×1920` (`--size 1080x1920`) vertical layout rather than cropping `16:9`.

---

## Fast 6-Step Workflow Per Episode

1. **Spawn episode:**
   ```sh
   sh new_episode.sh <episode-slug> "<target-parent-dir>"
   ```
2. **Setup & Fact-Check:** Run `sh plugin/skills/lemo-opuscar/scripts/setup.sh` in `~/lemo-opuscar` and fill `FACTS.md`.
3. **Treatment first (`TREATMENT.md`):** Complete all 8 sections (3 candidate structures, benchmark, shot list, beat sheet, cue map, sound design table) **before** inspecting `DEMO.md` or writing `film.js`. Vary the structure, opening, and ending from prior episodes.
4. **Voice & Timeline (`lines.json` → `timeline.js`):**
   ```sh
   ./build.sh voice
   ```
   Verify `0` ASR mismatches, then set `t0` / `dur` / `holdEnd` in `timeline.js` from `out/voices/dur.json`.
5. **Storyboard Gate:**
   ```sh
   ./build.sh storyboard
   ```
   Inspect `storyboard_sheet.jpg` (`readcheck.mjs` + visual layout check) and approve before full render.
6. **Full Build & QA:**
   ```sh
   FPS=24 GRAIN=0 POSTER_T=4.5 ./build.sh
   ```
   *(Match `FPS` and `GRAIN` to your chosen `STYLE.md`.)* `build.sh` renders the video, runs `mix.py` (reading `out/mix_meta.json` + `events.json`), masters `-14 LUFS` (`mux.sh`), checks `blackdetect` and no LemoLab sign-off, and builds `poster.jpg` + `thumbnail.jpg` / `thumbnail.png`.

---

## Copy-Paste Antigravity Prompt for Any New Episode

> Use the `/lemo-opuscar` skill and start a new YouTube explainer episode from the `yt-explainer` template for the topic: **[INSERT TOPIC OR LINK]**.
>
> Follow Lemo-Opuscar (`AGENTS.md`, `DIRECTOR.md`, `TECHNIQUE.md`) and `CHANNEL_PLAYBOOK.md`:
> 1. Run `setup.sh` and create the episode folder with `new_episode.sh <slug>`.
> 2. Pick the best Lemo-Opuscar style for the topic (or ask me if ambiguous) and follow its `STYLE.md` invariants.
> 3. Fact-check every date, number, completeness count, and myth in `FACTS.md` first, and label launch vs. release/first-flight years consistently.
> 4. Write a full `DIRECTOR.md` §4 `TREATMENT.md` (3 candidate structures, benchmark, beat sheet, cue map, sound table) before writing code—invent a fresh structure and ending tailored to the topic.
> 5. **Always use Kokoro `af_heart` (`speed: 1.0`) as the narrator voice** unless I explicitly ask for another voice. Frame any myth before busting it, keep the frame uncluttered, and generate a matching `WHY`-hook thumbnail (`?thumb=1`).
> 6. Run `./build.sh voice` (`0` ASR mismatches) → sync `timeline.js` → run `./build.sh storyboard` and **pause for my approval** on `storyboard_sheet.jpg` before running `./build.sh`.
