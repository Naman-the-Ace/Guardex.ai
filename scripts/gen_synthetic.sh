#!/usr/bin/env bash
# gen_synthetic.sh - pure-ffmpeg synthetic "CCTV-looking" scenes (no downloads).
# Generates 6 looping clips into assets/videos/synth_*.mp4 (1280x720@15, 30 s).
# Each scene has something moving in a fixed-camera view, not test bars.
set -u
cd "$(dirname "$0")/.."
mkdir -p assets/videos
D=24; S=1280x720; R=15
ENC="-c:v libx264 -preset veryfast -crf 26 -pix_fmt yuv420p -g $((R*2)) -an"

# 1. boxes sliding across a noisy concrete floor
ffmpeg -hide_banner -loglevel error -y \
  -f lavfi -i "color=c=0x3a3f4a:s=${S}:r=${R}:d=${D},noise=alls=3:allf=t" \
  -vf "drawbox=x='mod(80+260*t,1160)':y=300:w=130:h=85:color=0x8a6d3b@0.95:t=fill,drawbox=x='mod(1050-190*t,1160)':y=430:w=95:h=62:color=0x355e3b@0.95:t=fill,drawbox=x='mod(600+90*t,1160)':y=520:w=70:h=46:color=0x7a7f8a@0.9:t=fill" \
  $ENC assets/videos/synth_floor.mp4

# 2. conveyor belt: dark belt with scrolling slats and parcels
ffmpeg -hide_banner -loglevel error -y \
  -f lavfi -i "color=c=0x232323:s=${S}:r=${R}:d=${D},noise=alls=2:allf=t" \
  -vf "drawbox=x='mod(1200-320*t,1408)-64':y=330:w=110:h=70:color=0x9c7b4f@0.95:t=fill,drawbox=x='mod(500-320*t,1408)-64':y=470:w=80:h=50:color=0x6d5a3a@0.9:t=fill,drawbox=x='mod(-64+96*t,1344)':y=0:w=8:h=720:color=0x3a3a3a@0.8:t=fill" \
  $ENC assets/videos/synth_conveyor.mp4

# 3. flickering grid room (server-room-like)
ffmpeg -hide_banner -loglevel error -y \
  -f lavfi -i "color=c=0x050807:s=${S}:r=${R}:d=${D},noise=alls=4:allf=t" \
  -vf "drawgrid=w=64:h=64:t=2:c=0x1d3a2a@0.9,drawbox=x=200:y=200:w=90:h=30:color=red@0.9:t=fill:enable='lt(mod(t\,1)\,0.5)',drawbox=x=900:y=420:w=120:h=40:color=0x2a6a4a@0.8:t=fill:enable='gt(mod(t\,1)\,0.5)'" \
  $ENC assets/videos/synth_grid.mp4

# 4. slow pan over a noisy corridor (time-varying crop, fixed framing drift like a real cam)
ffmpeg -hide_banner -loglevel error -y \
  -f lavfi -i "color=c=0x2b2f38:s=1600x900:r=${R}:d=${D},noise=alls=3:allf=t" \
  -vf "crop=w=1280:h=720:x='160+140*sin(t/9)':y='90+40*cos(t/13)',drawbox=x=300:y=500:w=150:h=90:color=0x8a4a2a@0.85:t=fill" \
  $ENC assets/videos/synth_corridor.mp4

# 5. night scene with passing headlights
ffmpeg -hide_banner -loglevel error -y \
  -f lavfi -i "color=c=0x030308:s=${S}:r=${R}:d=${D},noise=alls=8:allf=t" \
  -vf "eq=brightness=-0.25,drawbox=x='mod(1300-500*t,1400)-50':y=430:w=46:h=20:color=0xfff2b0@0.95:t=fill,drawbox=x='mod(-100+380*t,1400)-50':y=520:w=38:h=16:color=0xffd070@0.8:t=fill" \
  $ENC assets/videos/synth_night.mp4

# 6. machinery: cellular automata sparks on dark metal
ffmpeg -hide_banner -loglevel error -y \
  -f lavfi -i "cellauto=size=640x360:rate=${R}" -t ${D} \
  -vf "scale=1280:720,eq=contrast=1.25:brightness=-0.1,noise=alls=3:allf=t" \
  $ENC assets/videos/synth_machinery.mp4

echo "synthetic clips:"
ls -la assets/videos/synth_*.mp4
