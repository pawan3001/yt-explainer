#!/bin/sh
# Losslessly split a large (>200 MB) master MP4 into two <200 MB copies at a chapter boundary timestamp (t_sec)
# Usage: ./split_parts.sh <master.mp4> <split_sec> [out_dir]
set -e
if [ "$#" -lt 2 ]; then
  echo "Usage: ./split_parts.sh <master.mp4> <split_sec> [out_dir]"
  exit 1
fi
IN="$1"
SPLIT="$2"
OUTDIR="${3:-$(dirname "$IN")/split_parts}"
BASE=$(basename "$IN" .mp4)
mkdir -p "$OUTDIR"

ffmpeg -y -hide_banner -i "$IN" -t "$SPLIT" -c copy -movflags +faststart "$OUTDIR/${BASE}-part1.mp4"
ffmpeg -y -hide_banner -ss "$SPLIT" -i "$IN" -c copy -movflags +faststart "$OUTDIR/${BASE}-part2.mp4"
ls -lh "$OUTDIR/${BASE}-part1.mp4" "$OUTDIR/${BASE}-part2.mp4"
