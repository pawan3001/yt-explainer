#!/bin/sh
# Concatenate multiple chapter MP4s (e.g. ch01/ch01.mp4 ch02/ch02.mp4 ...) into one 8+ min episode MP4
# Usage: ./concat_chapters.sh final_episode.mp4 ch01/ch01.mp4 ch02/ch02.mp4 ...
set -e
if [ "$#" -lt 3 ]; then
  echo "Usage: ./concat_chapters.sh <out.mp4> <ch1.mp4> <ch2.mp4> [...]"
  exit 1
fi
OUT="$1"
shift
LIST=$(mktemp)
trap 'rm -f "$LIST"' EXIT
for f in "$@"; do
  ABS=$(cd "$(dirname "$f")" && pwd)/$(basename "$f")
  printf "file '%s'\n" "$ABS" >> "$LIST"
done
ffmpeg -y -f concat -safe 0 -i "$LIST" -c copy "$OUT"
echo "Combined $(($#)) chapters -> $OUT"
ffmpeg -hide_banner -i "$OUT" -af ebur128 -f null - 2>&1 | tail -n 12
echo "--- QA: silence > 1.2s check ---"
ffmpeg -hide_banner -i "$OUT" -af "silencedetect=n=-45dB:d=1.2" -vn -f null - 2>&1 | grep -E "silence_start|silence_duration" || echo "No unintended >1.2s silences detected"
