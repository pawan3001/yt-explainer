#!/bin/sh
# Install the helper tools outside the plugin (default ~/.local/share/yt-explainer-tools). Nothing from them is copied into the plugin.
#   sh setup_tools.sh        HyperFrames (Apache-2.0) + ffmpeg-skill (MIT): caption safe area, map/caption blocks, export checks
#   sh setup_tools.sh rea    rea-video (Apache-2.0) in its own Python environment, plus its local models (about 250 MB): reference breakdowns
# No account, key or cloud service. If Datadog's Supply-Chain Firewall (scfw) is installed, every install goes through it; when it blocks
# a package, stop and show the user its findings: accepting a finding is the user's call.
# 2026-12-30: `rea` is blocked by a Medium Pillow advisory (GHSA-rr9w-vmjp-9cg9, no fixed release yet). The user chose to wait for a fix, so
# rea-video has not been installed or tested here. Retry when Pillow > 13.0.0 is out.
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
T=${YT_EXPLAINER_TOOLS:-$HOME/.local/share/yt-explainer-tools}
REA_COMMIT=52d2e0a2007272dc565961aba6fd198feba99139   # 2026-12-30
FW=$(command -v scfw || true)

if [ "$1" = rea ]; then
  R="$T/rea-video"; mkdir -p "$R/models" "$R/home"
  for PY in ${PYTHON_BIN:-python3.12 python3.13 python3.11 python3.10}; do command -v "$PY" >/dev/null && break; done
  [ -x "$R/venv/bin/python" ] || "$PY" -m venv "$R/venv"
  SPEC="rea-video[ocr] @ git+https://github.com/JuneYaooo/rea-video@$REA_COMMIT"
  if [ -n "$FW" ]; then "$FW" run --error-on-block --executable "$R/venv/bin/python" pip install "$SPEC"; else "$R/venv/bin/python" -m pip install "$SPEC"; fi
  # its OCR package brings a second OpenCV into the same folder: keep the headless one (as rea-video's own installer does)
  if "$R/venv/bin/python" -m pip show opencv-python >/dev/null 2>&1; then
    "$R/venv/bin/python" -m pip uninstall -y opencv-python >/dev/null
    V=$("$R/venv/bin/python" -m pip show opencv-python-headless | sed -n 's/^Version: //p')
    "$R/venv/bin/python" -m pip install --force-reinstall --no-deps "opencv-python-headless==$V" >/dev/null
  fi
  sh "$HERE/breakdown.sh" --fetch-models
  exit 0
fi

command -v node >/dev/null || { echo "Node.js 22.19 or newer is needed"; exit 1; }
mkdir -p "$T/node"
cat > "$T/node/package.json" <<'J'
{
  "name": "yt-explainer-tools",
  "private": true,
  "description": "Pinned helper tools for the yt-explainer plugin (kept outside the plugin folder)",
  "dependencies": {
    "ffmpeg-skill": "5.6.7",
    "hyperframes": "0.10.82"
  }
}
J
cd "$T/node"
if [ -n "$FW" ]; then "$FW" run --error-on-block npm install --ignore-scripts --no-audit --no-fund; else npm install --ignore-scripts --no-audit --no-fund; fi
HYPERFRAMES_NO_TELEMETRY=1 HYPERFRAMES_NO_UPDATE_CHECK=1 node_modules/.bin/hyperframes --version
node_modules/.bin/ffmpeg-skill --version
