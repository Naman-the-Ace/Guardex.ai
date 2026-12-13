#!/usr/bin/env bash
# bench_encoders.sh - measure real encode speed of candidate encoders at 720p15.
# Usage: bench_encoders.sh [duration_seconds]   (default 20)
# Writes a CSV row per encoder/preset to results/runs/bench_<epoch>.csv
# A preset is viable if speed >= 1.5 (we need 8+8 concurrent encodes).
set -u
DUR="${1:-20}"
SIZE="${BENCH_SIZE:-1280x720}"
FPS="${BENCH_FPS:-15}"
mkdir -p results/runs
OUT="results/runs/bench_$(date +%s).csv"
echo "encoder,preset,seconds,speed,bitrate_kbps" > "$OUT"

SRC="-f lavfi -i testsrc2=size=${SIZE}:rate=${FPS} -f lavfi -i sine=frequency=440:sample_rate=48000 -t ${DUR}"
# video-only source with a little noise so encoders see realistic content
SRCV="-f lavfi -i testsrc2=size=${SIZE}:rate=${FPS},noise=alls=6:allf=t -t ${DUR}"

run_bench() {
  local name="$1"; shift
  local preset="$1"; shift
  local out
  out=$(ffmpeg -hide_banner -loglevel info -stats $SRCV "$@" -f null - 2>&1)
  local speed br
  speed=$(printf '%s\n' "$out" | grep -o 'speed=[0-9.]*x' | tail -1 | sed 's/speed=//;s/x//')
  br=$(printf '%s\n' "$out" | grep -o 'bitrate=[0-9.]*kbits/s' | tail -1 | sed 's/bitrate=//;s/kbits\/s//')
  speed="${speed:-0}"; br="${br:-0}"
  echo "$name,$preset,$DUR,$speed,$br" | tee -a "$OUT"
}

GOP=$((FPS * 2))
COMMON="-pix_fmt yuv420p -g $GOP -bf 0 -an"

if ffmpeg -hide_banner -encoders 2>/dev/null | grep -q 'libx264 '; then
  run_bench libx264 veryfast "-c:v libx264 -preset veryfast -tune zerolatency $COMMON"
  run_bench libx264 ultrafast "-c:v libx264 -preset ultrafast -tune zerolatency $COMMON"
fi
if ffmpeg -hide_banner -encoders 2>/dev/null | grep -q 'libx265 '; then
  run_bench libx265 ultrafast "-c:v libx265 -preset ultrafast -x265-params keyint=${GOP}:min-keyint=${GOP}:scenecut=0:bframes=0:repeat-headers=1:log-level=error $COMMON"
  run_bench libx265 superfast "-c:v libx265 -preset superfast -x265-params keyint=${GOP}:min-keyint=${GOP}:scenecut=0:bframes=0:repeat-headers=1:log-level=error $COMMON"
fi
if ffmpeg -hide_banner -encoders 2>/dev/null | grep -q 'h264_nvenc'; then
  run_bench h264_nvenc p1 "-c:v h264_nvenc -preset p1 -tune ll -rc cbr -bf 0 -g $GOP"
  run_bench hevc_nvenc p1 "-c:v hevc_nvenc -preset p1 -tune ll -rc cbr -bf 0 -g $GOP"
fi
if ffmpeg -hide_banner -encoders 2>/dev/null | grep -q 'h264_vaapi'; then
  run_bench h264_vaapi low_power "-vaapi_device /dev/dri/renderD128 -c:v h264_vaapi -bf 0 -g $GOP" || echo "vaapi: no /dev/dri, skipped"
fi
echo "wrote $OUT"
