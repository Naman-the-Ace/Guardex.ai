# DECISIONS.md - architecture decision records

Format per ADR: context, options, decision, consequences.

## ADR-001: MediaMTX as the media server
- Context: need RTSP ingest/republish, WebRTC (WHEP), LL-HLS, fMP4 recording, control API, Prometheus metrics, all in one pinned binary.
- Options: go2rtc, SRS, Janus, mediasoup, GStreamer pipelines, MediaMTX.
- Decision: MediaMTX pinned at `bluenviron/mediamtx:1.22.1` (digest sha256:6f34ff2c...27219a). It is a single static binary covering every protocol the assignment needs, has a clean control API v3 that the dashboard API can poll for byte counters (required for the bandwidth metric), and supports fMP4 recording plus WHEP/LL-HLS out of the box.
- Consequences: one dependency instead of a pipeline of several. WebRTC H.265 read support must be verified empirically (see CODEC_COMPATIBILITY.md).

## ADR-002: two MediaMTX instances (camera-farm + nvr)
- Context: the NVR should only know cameras by RTSP URL + credentials, like a real deployment.
- Decision: instance #1 (`camera-farm`) is the "camera firmware" role (authenticated RTSP publish endpoints cam01..cam16); instance #2 (`nvr`) pulls from it via `source: rtsp://...`. Swapping in real cameras means changing source URLs only.
- Consequences: extra hop adds a small constant latency (measured in METRICS.md); keeps the product under test honest.

## ADR-003: WebRTC primary, LL-HLS secondary, transcode last resort
- Decision: H.264 tiles use WHEP passthrough. H.265 tiles try WHEP, then LL-HLS (hvc1) via native or MSE, then a server-side H.264 transcode companion path with a TRANSCODED badge. Choice is made per tile at runtime from browser capability detection.
- Consequences: headline metrics are passthrough-only; transcode cost is counted separately if used.

## ADR-004: vanilla JS frontend, no build step, vendored hls.js
- Decision: ES modules + vendored hls.min.js so the demo works offline with zero CDN.
- Consequences: no framework conveniences; tile logic is hand-rolled in a CameraTile class.

## ADR-005: one ffmpeg process per camera
- Decision: 16 ffmpeg subprocesses managed by a Python supervisor (no shell strings, arg lists only).
- Consequences: easy per-camera kill/restart for chaos tests, per-camera stats parsing, natural isolation. Cost: 16 processes; acceptable at 720p15 on CPU (verified by bench).

## ADR-006: 2-second fixed GOP, no B-frames, repeat headers on every keyframe
- Decision: GOP = 2 x fps, scenecut off, bframes=0, repeat-headers=1 (x265) / repeat-headers via libx264 flags, so late-joining viewers decode immediately and latency stays bounded.
- Consequences: slightly higher bitrate than adaptive GOP; required for fast channel join and stable latency metrics.

## ADR-007: H.265 cameras at roughly half the H.264 bitrate
- Decision: 720p15 profile uses ~1500-2000 kbps H.264 vs ~800-1100 kbps H.265.
- Consequences: makes the ingest bandwidth comparison between codecs meaningful in METRICS.md.

## ADR-008: CPU encoders by default inside Docker (libx264/libx265)
- Context: host is a Windows 11 laptop with RTX 2050, Docker Desktop on WSL2. NVENC inside a Linux container on Docker Desktop/Windows is unreliable (no GPU passthrough guarantee).
- Decision: `ENCODER_POLICY=cpu` default (libx264 veryfast zerolatency, libx265 ultrafast). GPU paths (nvenc/vaapi/videotoolbox/qsv) are opt-in via docker-compose.gpu.yml (NVIDIA container toolkit / /dev/dri) or `make sim-native` on the host. Default profile chosen from bench_encoders.sh output.
- Consequences: honest CPU numbers in METRICS.md; GPU path documented and attempted in Phase 10 with the real result recorded.

## ADR-009: container base images pinned by digest
- Decision: camera-sim `FROM ubuntu:24.04@sha256:168a88cc...c391` (apt ffmpeg 6.1.1 with libx264/libx265/drawtext, python 3.12.3). nvr-api `FROM python:3.12-slim-bookworm@sha256:44cf1793...8c64`. Media servers use `bluenviron/mediamtx:1.22.1@sha256:6f34ff2c...27219a`.
- Consequences: reproducible builds; no `latest` anywhere.

## ADR-010: recording retention kept small (30 min default) on this machine
- Context: host C: has ~26 GB free; Docker Desktop VM has 7.6 GiB RAM.
- Decision: recordSegmentDuration 1m, recordPartDuration 1s, RECORD_DELETE_AFTER default lowered to 30m; recordings on a named volume.
- Consequences: demo-safe disk usage; retention still configurable via .env.

## ADR-011: latency measured by burned-in ms clock + browser overlay + OCR
- Decision: probe mode burns START_EPOCH_MS + t*1000 into the frame (drawtext eif); dashboard ?probe=1 renders Date.now() beside it; Playwright screenshots are OCR'd (digits only) and latency = browser_ms - frame_ms. Host/container clock offset is checked and subtracted; abort if > 50 ms.
- Consequences: no special hardware; conservative if encoder lags (documented). Manual frame-by-frame cross-check documented in METRICS.md.

## ADR-012: Windows host without make
- Decision: Makefile targets Linux/macOS/WSL2; on plain Windows the README gives the equivalent `docker compose` commands. Verified manually with compose directly.
- Consequences: `make up` works in WSL2/Linux/macOS; Windows users run 2 compose commands.
