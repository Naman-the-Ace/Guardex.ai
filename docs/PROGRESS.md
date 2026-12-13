# PROGRESS.md - phase checklist

Last updated: 2026-12-13 (Phase 0 in progress)

## Phase 0: Setup and discovery
- [x] repo skeleton, .gitignore, .env.example, Makefile
- [x] environment discovery written to docs/ENVIRONMENT.md
- [x] docs/PROGRESS.md, docs/DECISIONS.md, docs/NOTES.md created
- [x] scripts/bench_encoders.sh written and run on host; default PROFILE=720p15 chosen (libx264 42.3x, libx265 34.9x single-encode speed; 8+8 concurrent fits in 16 threads). 2026-12-13: results/runs/bench_host_20261213_171702.csv
- [x] pinned image digests recorded (mediamtx 1.22.1, ubuntu 24.04, python 3.12-slim-bookworm)
- [x] first commit

## Phase 1: Media assets
- [x] scripts/fetch_videos.sh + assets/sources.txt (12 permissive Wikimedia Commons clips)
- [x] scripts/gen_synthetic.sh (6 lavfi scenes)
- [x] scripts/normalize_videos.sh -> assets/normalized/ (720p15 H.264 yuv420p)
- [x] assets/CREDITS.md (license + author per clip)
- [x] verify 2026-12-13: 17 normalized clips, ffprobe all h264/1280x720/15fps, durations 3.8-45 s; frames viewed (docs/images/frame_*.png)
- [x] commit

## Phase 2: Single camera vertical slice
- [ ] camera-farm (mediamtx #1) up with auth
- [ ] one ffmpeg H.264 camera publishing RTSP, burned-in name+clock
- [ ] nvr (mediamtx #2) pulling it, WHEP working in Chrome 158
- [ ] one H.265 camera + browser codec experiments
- [ ] docs/CODEC_COMPATIBILITY.md first draft
- [ ] WebRTC-in-Docker settings proven (ICE hosts, TCP fallback)
- [ ] commit

## Phase 3: Camera simulator at full scale
- [ ] config/cameras.yaml (16 cameras, 8 H.264 / 8 H.265)
- [ ] camera-sim: ffmpeg_cmd.py builder + unit tests
- [ ] supervisor with backoff, staggered start, SIGTERM handling
- [ ] control API on :8100 (start/stop/restart/flap/probe/chaos)
- [ ] encoder auto-detection, SIM_MODE=live default, copy fallback
- [ ] verify: ffprobe all 16 farm URLs (codec 8/8, GOP 2s, no B-frames), contact sheet
- [ ] commit

## Phase 4: NVR configuration and compose
- [ ] scripts/gen_nvr_config.py + committed config/mediamtx-nvr.yml
- [ ] recording fMP4 + retention, LL-HLS, WHEP, API, playback, metrics enabled
- [ ] docker-compose.yml with healthchecks and ordered startup
- [ ] verify: 16 paths ready on NVR, segments appearing, ffprobe via NVR RTSP
- [ ] commit

## Phase 5: nvr-api
- [ ] GET /api/cameras, /api/system, /api/events, /api/recordings, /api/chaos/*, /api/health
- [ ] WS /ws/status 1 Hz
- [ ] unit tests (bitrate calc, merge logic)
- [ ] verify with curl output
- [ ] commit

## Phase 6: Dashboard core
- [ ] 4x4 wall, CameraTile state machine, capability ladder, reconnect backoff
- [ ] top health bar, stats overlay, transport badges
- [ ] verify: Playwright screenshot, 16 LIVE tiles
- [ ] commit

## Phase 7: Dashboard extras
- [ ] enlarge/fullscreen, Esc, arrow keys, snapshot, event log, recordings panel, NO SIGNAL
- [ ] Playwright e2e incl. kill-cam05 recovery
- [ ] commit

## Phase 8: Resilience
- [ ] scripts/demo_chaos.sh, recovery times measured into docs/METRICS.md
- [ ] commit

## Phase 9: Metrics
- [ ] scripts/measure_bandwidth.py (ingest/egress, cross-check <10% diff)
- [ ] scripts/measure_latency.py (probe overlay + headed Chrome + OCR, clock check)
- [ ] 5-min runs, raw CSV/JSON/PNG to results/runs/<ts>/, final to results/final/
- [ ] docs/METRICS.md filled with real values
- [ ] commit

## Phase 10: Hardware encoding path
- [ ] NVENC-in-WSL2 attempt documented honestly (works / does not)
- [ ] GPU stats in health bar via nvidia-smi
- [ ] commit

## Phase 11: P2 stretch (only if all green)
- [ ] dual-stream sub-streams / layout switcher + tour / Prometheus endpoint / motion events

## Phase 12: Docs, polish, fresh-clone test
- [ ] README, ARCHITECTURE, TROUBLESHOOTING, DEMO_SCRIPT, SUBMISSION.md, LEARNING_GUIDE
- [ ] .github/workflows/ci.yml (lint + unit + config sync check)
- [ ] fresh-clone test: clone to temp, cp .env.example .env, make up, make smoke
- [ ] final commit
