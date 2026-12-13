#!/usr/bin/env bash
# verify_assets.sh - ffprobe every normalized clip and print a one-line summary.
set -u
cd "$(dirname "$0")/.."
export PATH="$HOME/.local/bin:$PATH"
n=0
for f in assets/normalized/*.mp4; do
  info=$(ffprobe -v error -select_streams v:0 \
    -show_entries stream=codec_name,width,height,avg_frame_rate \
    -show_entries format=duration -of csv=p=0 "$f" 2>&1 | tr '\n' ' ')
  echo "$info <- $(basename "$f")"
  n=$((n+1))
done
echo "total normalized clips: $n"
# contact sheet: 1 frame from up to 12 clips, 4x3 tile
i=0; inputs=""; 
for f in assets/normalized/*.mp4; do
  [ $i -ge 12 ] && break
  inputs="$inputs -ss 2 -i $f"
  i=$((i+1))
done
ffmpeg -hide_banner -loglevel error -y $inputs \
  -filter_complex "$(for j in $(seq 0 $((i-1))); do printf '[%d:v]scale=320:180,drawtext=text=%d:fontsize=24:fontcolor=yellow:x=8:y=8:box=1:boxcolor=black@0.6[%d];' $j $j $j; done | sed 's/;$/;/') $(for j in $(seq 0 $((i-1))); do printf '[%d]' $j; done) xstack=inputs=$i:layout=0_0|320_0|640_0|960_0|0_180|320_180|640_180|960_180|0_360|320_360|640_360|960_360[v]" \
  -map "[v]" -frames:v 1 docs/images/asset_contact_sheet.png
echo "wrote docs/images/asset_contact_sheet.png"
