#!/bin/sh
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
LIB=${LIB:-${LEMO_OPUSCAR_HOME:-$HOME/lemo-opuscar}}
SLUG=$(basename "$HERE")
TTS_MODE=${TTS_MODE:-kokoro}   # kokoro (af_heart offline) | edge (Microsoft neural online)
FPS=${FPS:-24}                # match chosen STYLE.md (e.g. 24 or 30)
GRAIN=${GRAIN:-0}             # match chosen STYLE.md (0 for clean vector/UI, 1-2 for paper/film)
POSTER_T=${POSTER_T:-4.5}
export LIB
[ -f "$LIB/core/render/video.mjs" ] || { echo "set LIB to the library folder"; exit 1; }

mkdir -p "$HERE/out"
cd "$LIB"

# 1. TTS + Whisper ASR check (0 mismatches required)
if [ "$TTS_MODE" = "edge" ]; then
  "$LIB/.venv/bin/python" core/tts/tts_zh.py "$HERE/lines.json" "$HERE/out/voices"
else
  "$LIB/.venv/bin/python" core/tts/tts.py "$HERE/lines.json" "$HERE/out/voices"
fi
"$LIB/.venv/bin/python" core/tts/asr_check.py "$HERE/lines.json" "$HERE/out/voices" --lang en

# Stop early in voice mode so timeline.js can be synced to out/voices/dur.json
if [ "$1" = "voice" ]; then
  echo "Voice ready. Update timeline.js from $HERE/out/voices/dur.json, then run ./build.sh storyboard"
  exit 0
fi

# 2. Export timeline metadata + assert subtitle hold >= max(1.8, dur + 0.6) & no cue overlaps
node -e "
import('$HERE/timeline.js').then(m => {
  const fs = require('fs');
  const durPath = '$HERE/out/voices/dur.json';
  const durs = fs.existsSync(durPath) ? JSON.parse(fs.readFileSync(durPath, 'utf8')) : {};
  const errs = [];
  m.VOICE_CUES.forEach((c, i) => {
    const realDur = durs[c.id] ?? c.dur;
    if (durs[c.id] != null && Math.abs(c.dur - durs[c.id]) > 0.25) {
      errs.push(c.id + ': timeline.js dur=' + c.dur + ' differs from dur.json=' + durs[c.id] + ' (>0.25s). Sync timeline.js!');
    }
    const minHold = Math.max(1.8, realDur + 0.6);
    if (c.holdEnd - c.t0 + 1e-6 < minHold) {
      errs.push(c.id + ': hold ' + (c.holdEnd - c.t0).toFixed(2) + 's < required ' + minHold.toFixed(2) + 's');
    }
    if (i > 0 && c.t0 < m.VOICE_CUES[i - 1].t0 + (durs[m.VOICE_CUES[i - 1].id] ?? m.VOICE_CUES[i - 1].dur)) {
      errs.push(c.id + ': overlaps previous voice line ' + m.VOICE_CUES[i - 1].id);
    }
  });
  if (errs.length) { console.error(errs.join('\n')); process.exit(1); }
  const cues = m.VOICE_CUES.map(c => ({t0: c.t0, t1: c.holdEnd, text: c.sub}));
  fs.writeFileSync('$HERE/out/cues.json', JSON.stringify(cues, null, 2));
  fs.writeFileSync('$HERE/out/mix_meta.json', JSON.stringify({dur: m.DUR, cues: m.VOICE_CUES, silences: m.SILENCES}, null, 2));
});
"

node core/render/events.mjs "$HERE" --out "$HERE/events.json"
"$LIB/.venv/bin/python" core/render/srt.py "$HERE/out/cues.json" "$HERE/subtitles_en.srt"
node core/render/readcheck.mjs "$HERE"

# 3. Storyboard-only mode (uses Lemo-Opuscar stills + labeled sheet)
if [ "$1" = "storyboard" ]; then
  "$LIB/.venv/bin/python" "$HERE/make_storyboard.py"
  exit 0
fi

# 4. Full render + mix + -14 LUFS master + poster + WHY thumbnail
node core/render/video.mjs "$HERE" --fps "$FPS" --workers 3 --out "$HERE/out/video.mp4"
"$LIB/.venv/bin/python" "$HERE/mix.py"
sh core/render/mux.sh "$HERE/out/video.mp4" "$HERE/out/mix.wav" "$HERE/$SLUG.mp4" "$FPS" "$GRAIN"

node core/render/still.mjs "$HERE" "$POSTER_T" --out "$HERE/out/poster_tmp"
cp "$HERE/out/poster_tmp/t_${POSTER_T}.jpg" "$HERE/poster.jpg"

node core/render/still.mjs "$HERE" 0 --q 'thumb=1' --out "$HERE/out/thumb_tmp"
cp "$HERE/out/thumb_tmp/t_0.jpg" "$HERE/thumbnail.jpg"
"$LIB/.venv/bin/python" -c "from PIL import Image; im = Image.open('$HERE/thumbnail.jpg').resize((1280, 720), Image.Resampling.LANCZOS); im.save('$HERE/thumbnail.png')"

# 5. Final DIRECTOR.md §11 QA checks (blackdetect, loudness, no LemoLab sign-off)
echo "--- QA: blackdetect ---"
ffmpeg -hide_banner -i "$HERE/$SLUG.mp4" -vf "blackdetect=d=0.04:pic_th=0.98" -an -f null - 2>&1 | grep -E "black_|Duration" || true
echo "--- QA: sign-off grep ---"
if grep -rniE "lemo ?lab|opus 5\.5" "$HERE" --exclude-dir=out --exclude-dir=stills --exclude=CREDITS --exclude=LICENSE --exclude=build.sh; then
  echo "ERROR: remove LemoLab / Opus 5.5 sign-off from film files"
  exit 1
fi
echo "DONE: $HERE/$SLUG.mp4"
