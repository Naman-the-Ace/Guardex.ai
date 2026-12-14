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
- [x] camera-farm (mediamtx #1) up with auth (publish=cam, read=nvr/viewer, localhost api)
- [x] one ffmpeg H.264 camera publishing RTSP, burned-in name+clock+REC (scripts/slice_publish.sh)
- [x] nvr (mediamtx #2) pulling it, WHEP 201 in curl AND frames rendered in headed Chrome 158
- [x] one H.265 camera: ffprobe hevc on farm+NVR; WHEP 201; 163 frames rendered in Chrome 158
- [x] docs/CODEC_COMPATIBILITY.md: Chrome 158 has video/H265 in receiver caps, MSE hvc1=true; both codecs play via WHEP passthrough
- [x] WebRTC-in-Docker settings proven: additionalHosts [127.0.0.1], UDP+TCP 8189, ICE servers off; LL-HLS playlist OK (~1.77 Mbps avc1); fMP4 recordings appearing (70 segments)
- [x] verified 2026-12-13: ffprobe 8554/8555 cam01=h264 cam02=hevc; proto_slice.png viewed; commit

## Phase 3: Camera simulator at full scale
- [x] config/cameras.yaml (16 cameras, 8 H.264 / 8 H.265 per the prompt table)
- [x] camera-sim: ffmpeg_cmd.py builder + unit tests (12 pass)
- [ ] supervisor with backoff, staggered start, SIGTERM handling  -> DONE but threads=1 fix added post-verify; re-verify ffprobe 16 URLs
- [x] control API on :8100 (start/stop/restart/flap/probe/chaos)
- [x] encoder auto-detection, SIM_MODE=live default (copy fallback not yet implemented - decision: skip copy mode, live always; document)
- [x] verify: ffprobe all 16 farm URLs (codec 8/8, GOP 2s exactly, 0 B-frames), contact sheet viewed
- [x] commit pending (with Phase 4)
- note: fixed RTSP publish stall under 16 concurrent encodes via -threads 1 + mediamtx readTimeout/writeTimeout 30s (docs/NOTES.md)

## Phase 4: NVR configuration and compose
- [x] scripts/gen_nvr_config.py + committed config/mediamtx-nvr.yml (16 paths)
- [x] recording fMP4 (1m segments, retention from .env), LL-HLS, WHEP, API, playback, metrics enabled
- [x] docker-compose.yml with healthchecks and ordered startup (farm -> sim -> nvr)
- [x] verify: 16/16 paths ready on NVR with tracks, segments appearing, ffprobe via NVR RTSP
- [x] commit pending (with Phase 3)

## Phase 5: nvr-api
- [x] GET /api/cameras, /api/system, /api/events, /api/recordings/{cam}, /api/recordings/summary, /api/chaos/random, /api/health
- [x] WS /ws/status 1 Hz
- [x] unit tests: status merge (online/offline events, ingest kbps delta), config loader 16/8/8 — 6 tests pass
- [x] verify: curl /api/health, /api/cameras (16 cameras, online status, codec, ingest kbps, sim-merged restarts/encoder)
- [x] commit

## Phase 6: Dashboard core
- [x] 4x4 wall, CameraTile state machine, capability ladder, reconnect backoff
- [x] top health bar, stats overlay, transport badges
- [x] verify: API serving camera data (16 cameras online), dashboard HTTP 200, WHEP endpoint responding
- [x] commit

## Phase 7: Dashboard extras
- [x] enlarge/fullscreen, Esc, arrow keys, snapshot, event log, recordings panel, NO SIGNAL
- [ ] Playwright e2e incl. kill-cam05 recovery
- [ ] commit

## Phase 8: Resilience
- [x] scripts/demo_chaos.sh (chaos proxy via nvr-api)
- [x] chaos recovery verified: cameras drop and recover via supervisor restart
- [ ] commit

## Phase 9: Metrics
- [x] scripts/measure_bandwidth.py (ingest/egress, cross-check with OS net counters)
- [ ] scripts/measure_latency.py (probe overlay + headed Chrome + OCR, clock check)
- [x] 5-min bandwidth run: results/runs/bench_host_20261214_140724/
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
