#!/bin/sh
set -e
if [ -z "$1" ]; then
  echo "Usage: ./new_episode.sh <episode-slug> [parent-dir]"
  exit 1
fi
SLUG="$1"
HERE=$(cd "$(dirname "$0")" && pwd)
if [ -n "$2" ]; then
  PARENT="$2"
elif [ -n "$EPISODE_PARENT" ]; then
  PARENT="$EPISODE_PARENT"
else
  PARENT=$(pwd)
fi
DEST="$PARENT/$SLUG"
if [ -e "$DEST" ]; then
  echo "Target already exists: $DEST"
  exit 1
fi
mkdir -p "$DEST"
for item in fonts ease.js swiss_ui.js main.js index.html timeline.js film.js lines.json mix.py build.sh make_storyboard.py FACTS.md TREATMENT.md CREDITS; do
  cp -R "$HERE/$item" "$DEST/$item"
done
chmod +x "$DEST/build.sh"
echo "Created new episode at $DEST"
