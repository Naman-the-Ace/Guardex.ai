#!/usr/bin/env bash
# normalize_videos.sh - turn everything in assets/videos/ into predictable
# 1280x720@15 yuv420p H.264 loop clips (~10 min each) in assets/normalized/.
# Clips are looped with the concat demuxer so the camera simulator can stream
# each file once to end (clean RTSP teardown) instead of -stream_loop, which
# breaks the RTSP session at every loop point.
set -u
cd "$(dirname "$0")/.."
mkdir -p assets/normalized assets/normalized/.work
shopt -s nullglob
TARGET_SECS=600
n=0

get_duration() {
  local f="$1" d
  d=$(timeout 25 ffprobe -v error -show_entries format=duration -of csv=p=0 "$f" 2>/dev/null)
  if [ -z "$d" ]; then
    d=$(ffmpeg -hide_banner -i "$f" 2>&1 | grep -o "Duration: [0-9][0-9]:[0-9][0-9]:[0-9][0-9]\.[0-9]*" | head -1 | grep -o "[0-9][0-9]:[0-9][0-9]:[0-9][0-9]\.[0-9]*")
  fi
  printf '%s' "$d"
}
for f in assets/videos/*.mp4 assets/videos/*.webm assets/videos/*.ogv assets/videos/*.mkv assets/videos/*.mov; do
  name=$(basename "$f"); name="${name%.*}"; name=$(printf '%s' "$name" | tr -c 'A-Za-z0-9_-' '_')
  out="assets/normalized/${name}.mp4"
  [ -s "$out" ] && { echo "skip (exists): $out"; continue; }
  dur=$(get_duration "$f")
  case "$dur" in ''|*N/A*) echo "SKIP (no duration): $f"; continue ;; esac
  dur_int=${dur%.*}
  if [ "$dur_int" -lt 2 ]; then echo "SKIP (too short, ${dur}s): $f"; continue; fi
  reps=$(( (TARGET_SECS + dur_int - 1) / dur_int ))
  list="assets/normalized/.work/${name}.list"
  : > "$list"
  abswin=$(printf '%s/assets/videos' "$PWD" | sed 's|^/mnt/\([a-z]\)/|\U\1:/|')
  abswin="${abswin//\\//}"
  i=0
  while [ "$i" -lt "$reps" ]; do
    echo "file '$abswin/$(basename "$f")'" >> "$list"
    i=$((i+1))
  done
  echo "normalize: $f (dur=${dur}s, x${reps} ~$((dur_int * reps))s) -> $out"
  ffmpeg -hide_banner -loglevel error -y -f concat -safe 0 -i "$list" \
    -vf "scale=1280:720:force_original_aspect_ratio=decrease,pad=1280:720:(ow-iw)/2:(oh-ih)/2:color=black,setsar=1,fps=15,format=yuv420p" \
    -c:v libx264 -preset veryfast -crf 20 -g 30 -pix_fmt yuv420p -an -t $TARGET_SECS "$out" || { echo "FAILED: $f"; rm -f "$out"; }
  rm -f "$list"
  n=$((n+1))
done
echo "normalized clips: $(ls assets/normalized/*.mp4 2>/dev/null | wc -l)"