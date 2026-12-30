# YouTube Explainer Channel Playbook (`yt-explainer-template`)

This template pairs **Lemo-Opuscar** (`AGENTS.md`, `DIRECTOR.md`, `TECHNIQUE.md`) with our channel's lessons learned so each new video is accurate, distinctive, and finishes in minimal iterations.

**Authority order:**
1. **Lemo-Opuscar rules always govern** the creative & technical pipeline (`setup.sh`, `FACTS.md`, `TREATMENT.md` before demo/code, varied structures/openings/endings per episode, `core/` tools, `-14 LUFS`, and `DIRECTOR.md` §11 delivery checks).
2. **Channel defaults below** supply repeatable visual/audio preferences without locking you out of other Lemo-Opuscar styles or structures when a topic calls for them.

---

## Channel Preferences & Lessons Learned

- **Style authority:** Let **Lemo-Opuscar** pick or recommend whichever of its 99 styles fits the topic best (`swiss-motion`, `blueprint`, `iso-infographic`, `teardown`, `pictogram-motion`, `chalkboard`, `dark-keynote`, `satellite-briefing`, etc.) and follow that style's `STYLE.md` (`FPS`, `GRAIN`, palette, camera, sound palette). If ambiguous, compare 2 candidate styles' demos side-by-side before coding. *(Note: `swiss_ui.js` in this folder is just an optional starter helper if you pick a 2D grid style; replace or rewrite `film.js` for any other style.)*
- **Clean frame preference:** Avoid decorative top-right chapter/bar counters unless `STYLE.md` requires HUD telemetry there.
- **Channel Narrator Voice (locked default):** Always use Kokoro **`af_heart`** (`speed: 1.0`) — the exact voice used in the airplane video — **unless explicitly asked to use another voice** (do not substitute `af_sarah`, `af_bella`, or another narrator on your own; only set `TTS_MODE=edge` if explicitly requested). Always pass `asr_check.py` with **0 mismatches** before locking `timeline.js`:
  - Avoid homophones in `text` (`deli`→*Delhi*, `parities`→*parodies*, `their`→*they're*, `It still`→*It's still*, `capital`→*Capitol*, `won` vs `1`, `a four` vs `before`, `solved` vs `solve`).
  - Watch compound technical words, rare place/person names, ordinals, times, and acronyms (`photodiode`, `Denso Wave`, `Reed-Solomon`, `Diomede`, `Gaurishankar`, `Kotchen`, `Luhn`→`"asr": "Loon"`, `GS1`, `UTC`, `18th`/`30th`/`31st`, `a.m.`, `1-1-3-1-1`), adding `"asr"` overrides proactively where spoken pronunciation differs from Whisper spelling.
- **Fact-check, clarity & myth framing (learned from Episodes 1–4):**
  - Fill out [FACTS.md](FACTS.md) *before* scripting: verify every year, slot count (check for outliers like Boeing `717`), and technical code.
  - Never mix program launch years with first-flight/release years without explicit labels (`LAUNCHED 2006` vs `1963`).
  - When busting a myth, introduce the myth **first** in both voiceover and visuals, then slice/cut to the true fact.
  - **Never hand-wave the core "how A becomes B" step:** Always trace the concrete end-to-end mechanism with a worked example, and lead with a physical everyday problem + simple analogy (*Fast vs. Slow Swipe → 1-unit ruler → 7-square parking spot*) before introducing formal terms.
  - **Plan-first on rewrites:** When simplifying or restructuring an existing section after feedback, pitch a concise beat-by-beat rewrite plan and get approval before editing code or rendering.
- **Framing, motion density, render guards & custom illustrations:**
  - Keep `3D Map` / geographic views framed at recognizable **country/continent scale** with bright polygon highlights (avoid extreme disorienting zooms, and guard `180°` Date Line unwraps).
  - Never leave empty static camera pans: pair spoken facts with **large readable typography, cards, comparison bars, clocks, and kinetic motion-graphics entrances** (spring pops, sliding rules, extending leader lines). For `3+` or `8+` min explainers, pair motion graphics with custom `image-generator` illustrations styled explicitly to match the episode's `STYLE.md` palette inside each chapter's local `assets/` folder (`serve.mjs` constraint).
  - **Style render guards:** For clean no-grain styles (`GRAIN=0`), add subtle continuous camera push/drift so `freezedetect` passes; lift dark-stage backgrounds (`dark-keynote`) slightly above `#050507` so `blackdetect` stays `0`; keep overshoot/`back`-eased text `>= 60 px` inset from frame edges so `readcheck.mjs` never fails `"never fully visible"`.
- **Pacing, shortening, style variants & multi-chapter builds:**
  - Right-size runtime upfront (`4–5 min` vs `8:30–9:15` for `8+ min` mid-roll target); keep cold opens `<= 8–10 s` after narration starts, and never drop full reference sets (like digits `0–9`) when trimming padding.
  - Split `> 3–8+ min` deep dives into modular `90–120 s` chapters (`ch01/`..`ch0N/`), keeping inter-chapter dead air tight (`t0 ≈ 0.4 s`, `0.3–0.45 s` inter-line gaps, `0.4–0.6 s` trailing holds). Assemble with `concat_chapters.sh` + `merge_srt.py` (and `split_parts.sh` if a heavy 3D master exceeds `200 MB` for remote review), then verify `silencedetect`, `freezedetect`, motion strips, `-14 LUFS`, and `0` black frames on the rendered MP4.
  - When exploring **style variants**, build one style per session (`/compact` between styles), copy `FACTS.md` and `out/voices/`, and keep every QA check intact. When shortening via non-destructive EDL time-remap, keep `dur.json` built from the full `lines.json` and re-run `readcheck.mjs`.
- **Timeline sync rule:** Run `./build.sh voice` first so `out/voices/dur.json` gives real spoken durations, update `timeline.js` from those exact durations, then run `./build.sh storyboard` and `./build.sh`. `build.sh` automatically checks that `timeline.js` matches `dur.json` and that every subtitle holds `>= max(1.8s, dur + 0.6s)`.
- **Thumbnail:** Auto-generated via `?thumb=1` (`drawWhyThumbnail` in `swiss_ui.js` or custom style-matched canvas, `thumbnail.jpg` 1920×1080 + `thumbnail.png` 1280×720). Propose 2–3 headline candidates (both a **`WHY`-hook** and a **clear whole-video summary title**) with bright contrast that stands out in YouTube dark-mode feeds without duplicating the video title verbatim.
- **Format:** `1920×1080` (`16:9`) for standard YouTube. For a **YouTube Short (`<= 2 min`)**, let the user pick points from a timed outline, write a fresh cohesive script, sync beats to `words.json`, keep caption gaps `>= 0.7 s`, and render a dedicated `1080×1920` (`--size 1080x1920`) layout with all captions inside `x 48–888`, `y <= 1248` (checked by the skill's `assets/tools/safe_area_check.mjs`) rather than cropping `16:9`.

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
   *(Match `FPS` and `GRAIN` to your chosen `STYLE.md`.)* `build.sh` renders the video, runs `mix.py` (reading `out/mix_meta.json` + `events.json`), masters `-14 LUFS` (`mux.sh`), checks `blackdetect` and no LemoLab sign-off, and builds `poster.jpg` + `thumbnail.jpg` / `thumbnail.png`. For multi-chapter (`8+ min`) builds, render each `chXX/` folder, join with `concat_chapters.sh`, merge captions with `merge_srt.py`, and run `blackdetect` on the combined MP4.

---

## Copy-Paste Antigravity Prompt for Any New Episode

> Use the `/yt-explainer` skill and start a new YouTube explainer episode from the template for the topic: **[INSERT TOPIC OR LINK]**.
>
> Follow Lemo-Opuscar (`AGENTS.md`, `DIRECTOR.md`, `TECHNIQUE.md`) and `CHANNEL_PLAYBOOK.md`:
> 1. Run `setup.sh` and create the episode folder with `new_episode.sh <slug>` (or modular `ch01`..`ch0N` chapters if `8+ min`).
> 2. Pick the best Lemo-Opuscar style for the topic (or compare 2 candidates so I can choose) and follow its `STYLE.md` invariants.
> 3. Fact-check every date, number, completeness count, and myth in `FACTS.md` first, label launch vs. release/first-flight years consistently, trace the concrete end-to-end mechanism (analogy before jargon), and pair with style-matched editorial illustrations when helpful.
> 4. Write a full `DIRECTOR.md` §4 `TREATMENT.md` (3 candidate structures, benchmark, beat sheet, cue map, sound table) before writing code—invent a fresh structure and ending tailored to the topic.
> 5. **Always use Kokoro `af_heart` (`speed: 1.0`) as the narrator voice** unless I explicitly ask for another voice. Frame any myth before busting it, keep the frame uncluttered, and generate a matching `WHY`-hook thumbnail (`?thumb=1`).
> 6. Run `./build.sh voice` (`0` ASR mismatches) → sync `timeline.js` → run `./build.sh storyboard` and **pause for my approval** on `storyboard_sheet.jpg` before running `./build.sh`.
