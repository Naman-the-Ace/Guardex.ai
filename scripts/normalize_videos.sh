#!/usr/bin/env bash
# normalize_videos.sh - turn everything in assets/videos/ into a predictable
# 1280x720@15 yuv420p H.264 loop clip (20-45 s) in assets/normalized/.
# The camera simulator decodes these, so decode cost stays cheap and constant.
set -u
cd "$(dirname "$0")/.."
mkdir -p assets/normalized
shopt -s nullglob
n=0
for f in assets/videos/*.mp4 assets/videos/*.webm assets/videos/*.ogv assets/videos/*.mkv assets/videos/*.mov; do
  name=$(basename "$f"); name="${name%.*}"; name=$(printf '%s' "$name" | tr -c 'A-Za-z0-9_-' '_')
  out="assets/normalized/${name}.mp4"
  [ -s "$out" ] && { echo "skip (exists): $out"; continue; }
  dur=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$f" 2>/dev/null)
  case "$dur" in ''|*N/A*) echo "SKIP (no duration): $f"; continue ;; esac
  seg=45; off=0
  if (( $(echo "$dur > 60" | bc -l 2>/dev/null || echo 0) )); then off=$(echo "($dur - 50) / 2" | bc -l 2>/dev/null || echo 0); fi
  if (( $(echo "$dur < $seg" | bc -l 2>/dev/null || echo 0) )); then seg=$dur; off=0; fi
  echo "normalize: $f (dur=${dur}s, from ${off}s, ${seg}s) -> $out"
  ffmpeg -hide_banner -loglevel error -y -ss "$off" -i "$f" -t "$seg" \
    -vf "scale=1280:720:force_original_aspect_ratio=decrease,pad=1280:720:(ow-iw)/2:(oh-ih)/2:color=black,setsar=1,fps=15,format=yuv420p" \
    -c:v libx264 -preset veryfast -crf 20 -g 30 -pix_fmt yuv420p -an "$out" || { echo "FAILED: $f"; rm -f "$out"; }
  n=$((n+1))
done
echo "normalized clips: $(ls assets/normalized/*.mp4 2>/dev/null | wc -l)"
