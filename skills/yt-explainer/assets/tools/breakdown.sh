#!/bin/sh
# Optional: break down a reference video with rea-video, offline and tools-only.
#   sh breakdown.sh REFERENCE.mp4 OUT_DIR [extra decompose options, e.g. --no-ocr]
# rea-video lives in its own environment (setup_tools.sh rea). Here it runs with no API keys, no vision model, and inside a macOS sandbox
# that blocks the network, so it cannot send anything anywhere. The reference is only read; results go to OUT_DIR.
# Start with OUT_DIR/VIDEO.md. Tools-only labels ("live action / AI / code") on re-compressed downloads are weaker: look at the storyboard.
set -e
R=${YT_EXPLAINER_TOOLS:-$HOME/.local/share/yt-explainer-tools}/rea-video
BIN="$R/venv/bin/rea-video"
[ -x "$BIN" ] || { echo "rea-video is not installed (optional step): sh $(cd "$(dirname "$0")" && pwd)/setup_tools.sh rea"; exit 1; }
# a clean environment: whatever keys the shell has (Gemini, OpenAI, REA_VLM_*) never reach it
clean() { env -i HOME="$HOME" PATH="$PATH" TMPDIR="${TMPDIR:-/tmp}" LANG=en_US.UTF-8 REA_VIDEO_LANG=en REA_VIDEO_HOME="$R/home" REA_VIDEO_MODELS="$R/models" "$@"; }

if [ "$1" = --fetch-models ]; then   # the only step with network access: a generated test clip, so no video of yours is open while it downloads
  D=$(mktemp -d)
  ffmpeg -hide_banner -loglevel error -f lavfi -i testsrc2=s=640x360:r=24:d=4 -f lavfi -i sine=f=300:d=4 -shortest "$D/clip.mp4"
  clean "$BIN" decompose "$D/clip.mp4" -o "$D/out" --lang en --ocr-lang en >"$D/log" 2>&1 || { tail -20 "$D/log"; exit 1; }
  ls -lh "$R/models"; exit 0
fi

[ -f "$1" ] && [ -n "$2" ] || { sed -n '3p' "$0"; exit 2; }
V=$(cd "$(dirname "$1")" && pwd)/$(basename "$1"); O=$2; shift 2
for a in "$@"; do case "$a" in --vlm|--env-file*) echo "tools-only mode: $a is not allowed here"; exit 2;; esac; done
mkdir -p "$O"; O=$(cd "$O" && pwd)
command -v sandbox-exec >/dev/null || { echo "sandbox-exec (macOS) is needed to keep this step offline"; exit 1; }
clean sandbox-exec -p '(version 1)(allow default)(deny network*)' "$BIN" decompose "$V" -o "$O" --lang en --ocr-lang en "$@"
echo "Read $O/VIDEO.md first"
