#!/usr/bin/env bash
# slice_publish.sh - Phase 2 helper: publish ONE camera to the farm with a
# burned-in name + live clock, like camera firmware would.
# Usage: CAM=cam01 CODEC=h264 CLIP=assets/normalized/x.mp4 FONT=/path/font.ttf bash scripts/slice_publish.sh
# The filtergraph is written to a temp file and loaded with -filter_complex_script
# so no shell-level escaping of ':', '%' or ',' is needed.
set -u
cd "$(dirname "$0")/.."
CAM="${CAM:-cam01}"
CODEC="${CODEC:-h264}"
CLIP="${CLIP:-assets/normalized/synth_floor.mp4}"
NAME="${NAME:-CAM 01 SLICE}"
FONT="${FONT:-/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf}"
BR="${BR:-1800k}"
PORT="${FARM_RTSP_PORT:-8554}"
GOP=30

# filtergraph file must live in the CWD: when ffmpeg runs as a Windows exe via
# WSL interop it cannot read WSL /tmp paths, but relative paths work.
VF_FILE=".slice_vf.$$"
trap 'rm -f "$VF_FILE"' EXIT
# single-quoted heredoc: everything literal; sed replaces placeholders after.
cat > "$VF_FILE" <<'EOF'
[0:v]drawtext=fontfile='__FONT__':text='__NAME__':fontcolor=white:fontsize=28:box=1:boxcolor=black@0.55:boxborderw=6:x=16:y=14,
drawtext=fontfile='__FONT__':text='%{localtime\:%Y-%m-%d %H.%M.%S}':fontcolor=white:fontsize=26:box=1:boxcolor=black@0.55:boxborderw=6:x=w-tw-16:y=14,
drawtext=fontfile='__FONT__':text='REC':fontcolor=white:fontsize=22:box=1:boxcolor=red@0.75:boxborderw=6:x=16:y=h-th-14,
drawtext=fontfile='__FONT__':text='●':fontcolor=red:fontsize=26:x=16+tw+8:y=h-th-16:enable='lt(mod(t\,1)\,0.6)',
drawtext=fontfile='__FONT__':text='__CAM__':fontcolor=white:fontsize=20:box=1:boxcolor=black@0.55:boxborderw=5:x=w-tw-14:y=h-th-12[v]
EOF
# escape ':' -> '\:' (required even inside quotes in a filtergraph) and '%' -> '%%'
# use bash substitution, not sed: sed replacement would drop the backslash again
NAME_ESC=$(printf '%s' "$NAME" | sed 's/%/%%/g; s/:/\\:/g')
FONT_ESC=$(printf '%s' "$FONT" | sed 's/:/\\:/g')
VF=$(cat "$VF_FILE")
VF=${VF//__FONT__/$FONT_ESC}
VF=${VF//__NAME__/$NAME_ESC}
VF=${VF//__CAM__/$CAM}
VF=$(printf '%s' "$VF" | tr '\n' ' ')

if [ "$CODEC" = h265 ]; then
  ENC="-c:v libx265 -preset ultrafast -x265-params keyint=${GOP}:min-keyint=${GOP}:scenecut=0:bframes=0:repeat-headers=1:log-level=error -b:v ${BR} -maxrate ${BR} -pix_fmt yuv420p -profile:v main"
else
  ENC="-c:v libx264 -preset veryfast -tune zerolatency -b:v ${BR} -maxrate ${BR} -bufsize 2M -pix_fmt yuv420p -profile:v main -g $GOP -bf 0"
fi

echo "publishing $CAM ($CODEC) from $CLIP -> rtsp://localhost:${PORT}/$CAM"
exec ffmpeg -hide_banner -loglevel warning -stats \
  -re -stream_loop -1 -i "$CLIP" \
  -filter_complex "$VF" -map "[v]" \
  $ENC -an \
  -f rtsp -rtsp_transport tcp "rtsp://${CAM_USER:-cam}:${CAM_PASS:-cam-demo-pass-123}@localhost:${PORT}/${CAM}"
