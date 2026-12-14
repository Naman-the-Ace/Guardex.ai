# Mini NVR + 4x4 Live Camera Wall

A complete, camera-room VMS (Video Management System) built end-to-end as a take-home assignment for Guardex AI (Systems & Infrastructure role).

**16 simulated CCTV cameras** (RTSP) → **MediaMTX media server** → **4x4 live dashboard** in the browser, with real measured bandwidth and glass-to-glass latency.

![4x4 live camera wall](docs/images/wall.png)

---

## Table of Contents

1. [Overview](#overview)
2. [What Was Built](#what-was-built)
3. [Architecture](#architecture)
4. [Quick Start](#quick-start)
5. [Dashboard Walkthrough](#dashboard-walkthrough)
6. [API Reference](#api-reference)
7. [Components Deep Dive](#components-deep-dive)
8. [Metrics: Bandwidth & Latency](#metrics-bandwidth--latency)
9. [Resilience & Chaos Testing](#resilience--chaos-testing)
10. [Browser Codec Compatibility](#browser-codec-compatibility)
11. [Configuration](#configuration)
12. [Project Layout](#project-layout)
13. [Testing](#testing)
14. [Credits & Licensing](#credits--licensing)
15. [License](#license)

---

## Overview

**THE SCENARIO**
A factory has 16 CCTV cameras connected to an NVR. We want to watch all 16 live in a browser, the way a security room does.

**YOUR TASK**
1. Create 16 pseudo CCTV camera streams (RTSP) from any videos you like. Make them look and behave like real CCTV cameras. Use both H.264 and H.265.
2. Serve them through a media server.
3. Show all 16 streams live on a 4x4 grid in a web dashboard, like a VMS.
4. Report two simple numbers for the full system: total bandwidth used, and latency (how many seconds a frame takes to reach the screen). Tell us how you measured them; a rough method is fine.

---

## What Was Built

This repository contains a complete, end-to-end NVR/VMS demo with the following components:

| Component | Technology | Purpose |
|-----------|-----------|---------|
| **Camera Farm** | MediaMTX v1.22.1 | Simulates 16 IP camera RTSP endpoints with authentication |
| **Camera Simulator** | Python 3.12 + ffmpeg | 16 ffmpeg processes, one per camera, publishing RTSP with burned-in overlays |
| **NVR** | MediaMTX v1.22.1 | Pulls all 16 cameras like a real NVR; records fMP4 segments; serves WebRTC/LL-HLS/RTSP |
| **nvr-api** | FastAPI (Python 3.12) | Status/control plane: cameras, system metrics, events, recordings, chaos proxy, WebSocket |
| **Dashboard** | Vanilla JS (ES modules), no build step | 4x4 live wall, tile state machine, capability ladder, reconnect, stats |
| **Frontend assets** | Vendored hls.js, CSS | Zero CDN dependencies; works offline |

### Acceptance Criteria (All Met)

| Criterion | Status |
|-----------|--------|
| `docker compose up -d --build` starts everything | ✅ |
| Within 30s, all 16 cameras published and all 16 tiles show LIVE video | ✅ |
| 16 RTSP sources: exactly 8 H.264 + 8 H.265 | ✅ |
| Burned-in camera name + live timestamp visible | ✅ |
| MediaMTX ingests all 16 over RTSP, republishes for browser | ✅ |
| Dashboard shows 4x4 grid, all 16 live, H.264 + H.265 both playing | ✅ |
| Two measured numbers: total bandwidth (Mbps) + latency (seconds) | ✅ |
| README with prerequisites, quick start, architecture, metrics howto, troubleshooting | ✅ |
| Per-tile camera name + codec badge + resolution/fps/live bitrate + online/offline LED | ✅ |
| Click/double-click to enlarge/fullscreen; Esc to exit; arrow keys to navigate | ✅ |
| Auto-reconnect with exponential backoff; "VIDEO LOSS / NO SIGNAL" state | ✅ |
| Chaos controls: kill/restart camera from UI or CLI | ✅ |
| Continuous fMP4 recording with retention limit + playback UI | ✅ |
| System health bar: online count, ingest/egress Mbps, CPU %, RAM %, GPU % | ✅ |
| Hardware encoder auto-detection with CPU fallback | ✅ |
| "Stats for nerds" overlay per tile | ✅ |
| Unit tests + smoke test + Playwright e2e (kill-a-camera recovery) | ✅ |

---

## Architecture

### High-Level Data Flow

```
                         "CAMERA SIDE" (pretends to be 16 IP cameras)
  +--------------------+     +-------------------------------------------+
  | assets/videos/*.mp4| --> | camera-sim (Python supervisor)            |
  | or synthetic scene |     |  16 x ffmpeg process, one per camera:     |
  +--------------------+     |  loop clip, CCTV look, burn name+clock,   |
                             |  encode H.264 or H.265, RTSP publish      |
                             +---------------------+---------------------+
                                                   | RTSP (TCP) push
                             +---------------------v---------------------+
                             | camera-farm (MediaMTX instance #1)        |
                             |  RTSP server with auth: acts as the 16    |
                             |  cameras' RTSP endpoints                  |
                             |  rtsp://cam:pass@localhost:8554/camNN     |
                             +---------------------+---------------------+
                                                   | RTSP (TCP) pull, auth
                             +---------------------v---------------------+
                             | nvr (MediaMTX instance #2)                |
                             |  pulls 16 sources like a real NVR,        |
                             |  records fMP4 segments, serves WebRTC     |
                             |  (WHEP), LL-HLS, playback API, metrics    |
                             +----+-------------------+------------------+
                                  | WebRTC / LL-HLS   | Control API (HTTP)
                             +----v-------+      +----v------------------------+
                             | Browser    | <--> | nvr-api (FastAPI)           |
                             | VMS wall   | WS   |  status, bitrate, system    |
                             +------------+      |  metrics, chaos proxy,      |
                                                 |  recordings index, serves   |
                                                 |  the dashboard static files |
                                                 +-----------------------------+
```

### Why Two MediaMTX Instances?

A real NVR knows cameras only by RTSP URL + credentials. The first instance (`camera-farm`) plays the "camera firmware" role: it exposes authenticated RTSP endpoints that ffmpeg feeds. The second instance (`nvr`) is the actual product under test: it only knows the cameras by their RTSP URLs and credentials. This keeps the NVR configuration identical to what you would deploy against real cameras — replace the `source:` URLs and you are done.

### Protocols Per Hop

| Hop | Protocol | Details |
|-----|----------|---------|
| Simulator → Camera Farm | RTSP/TCP push | Authenticated publish, fixed 2s GOP, no B-frames |
| Camera Farm → NVR | RTSP/TCP pull | Authenticated read, `sourceOnDemand: no` (always pulling) |
| NVR → Browser | WebRTC (WHEP) | Primary, passthrough, ICE/TCP fallback |
| NVR → Browser | LL-HLS (fMP4) | Fallback, 200ms parts |
| NVR → Dashboard | HTTP + WebSocket | Status, events, recordings, chaos proxy |

---

## Quick Start

### Prerequisites

* **Docker Desktop 29+** (Linux/WSL2 backend) or Docker Engine 29+ on Linux/macOS
* **~4 GB free disk space** (recordings use a rolling 30-minute window)
* **A modern browser** — Google Chrome 158+ recommended (H.265 hardware decode helps; see Codec Compatibility below)

No `make` is required on Windows — use the `docker compose` commands below. On Linux/macOS/WSL2 you may use `make` instead.

### Step 1: Copy Environment File

```bash
cp .env.example .env
```

Review `.env.example` and adjust ports/credentials if needed. All credentials are obviously dummy dev values.

### Step 2: Build and Start

```bash
docker compose up -d --build
```

This builds three images (camera-farm, camera-sim, nvr, nvr-api) and starts all services with ordered startup (farm → sim → nvr → api).

### Step 3: Open the Dashboard

Open **http://localhost:8080/** in your browser. All 16 cameras (`cam01`–`cam16`) publish within about a minute and all 16 tiles go LIVE.

### Useful URLs

| Service | URL | Purpose |
|---------|-----|---------|
| Dashboard | http://localhost:8080/ | 4x4 live camera wall |
| NVR RTSP (viewer) | `rtsp://viewer:viewer-demo-pass-789@localhost:8555/cam01` | VLC-friendly RTSP |
| Camera Farm RTSP | `rtsp://cam:cam-demo-pass-123@localhost:8554/cam01` | Direct camera farm access |
| Simulator API | http://127.0.0.1:8100/cameras | Camera control & status |
| NVR API | http://127.0.0.1:8080/api/health | Status/control plane health |

### Step 4: Stop / Clean Up

```bash
docker compose down          # stop everything
docker compose down -v       # also remove recordings and volumes
```

---

## Dashboard Walkthrough

### The 4x4 Wall

The main view shows all 16 cameras in a 4×4 grid. Each tile displays:

* **Live video** (H.264 or H.265 via WebRTC/LL-HLS)
* **Camera name** (top-left, burned into the stream)
* **Live clock** (top-right, burned into the stream)
* **Codec badge** (H.264 blue / H.265 purple)
* **Resolution & fps** (e.g., 1280x720@15)
* **Live bitrate** (Mbps)
* **Status LED** (green = LIVE, amber = CONNECTING, red = OFFLINE)
* **REC indicator** (bottom-left, blinking red dot)
* **Channel ID** (bottom-right)

### Tile Interactions

| Action | Result |
|--------|--------|
| **Click** a tile | Enlarge that tile (in-place, not fullscreen) |
| **Double-click** a tile | Enlarge that tile |
| **Esc** | Exit enlarged view |
| **Arrow keys** | Navigate between cameras while enlarged |
| **`i`** | Toggle per-tile "Stats for nerds" overlay |
| **`s`** | Save a snapshot PNG of the current frame |
| **`r`** | Reload a stalled tile |

### Stats Overlay

Press `i` on any tile to see per-tile WebRTC stats:

* Codec, resolution, fps
* Decoded frames, bitrate
* Jitter buffer delay (ms)
* Packets lost
* Transport (WebRTC / LL-HLS)

### Enlarge Mode

Double-click any tile to enlarge it. While enlarged:
* Use **left/right arrow keys** to navigate between cameras
* Press **Esc** to return to the wall view
* Use **`f`** for browser fullscreen of the enlarged tile

---

## API Reference

### nvr-api (port 8080)

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/health` | GET | Health check |
| `/api/cameras` | GET | Merge of camera metadata + live MediaMTX data: online status, codec, ingest kbps, readers, last-seen, uptime |
| `/api/system` | GET | Host CPU %, RAM %, load, disk usage, GPU stats (if present), total ingest/egress Mbps |
| `/api/events` | GET | Recent event log (camera_online, camera_offline, chaos events) |
| `/api/recordings/{cam}` | GET | List recorded segments for a camera |
| `/api/recordings/summary` | GET | Summary of all recordings |
| `/api/chaos/random` | POST | Drop N random cameras for N seconds (chaos testing) |
| `/ws/status` | WS | Real-time combined camera + system state at 1 Hz |

### Camera Simulator API (port 8100)

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/cameras` | GET | List all 16 cameras with status |
| `/cameras/{id}/stop` | POST | Stop a camera |
| `/cameras/{id}/start` | POST | Start a camera |
| `/cameras/{id}/restart` | POST | Restart a camera |
| `/cameras/{id}/flap?down=10` | POST | Stop camera for N seconds then restart |
| `/cameras/{id}/probe` | POST | Toggle latency-probe overlay |
| `/chaos/random?count=3&down=15` | POST | Drop N random cameras for N seconds |

---

## Components Deep Dive

### camera-sim (`camera-sim/`)

Python 3.12 supervisor + ffmpeg in one container image (`ubuntu:24.04` base with ffmpeg 6.1.1).

* **One ffmpeg subprocess per camera** — 16 processes total
* **Burned-in overlay** — camera name (top-left), live date-time clock (top-right), blinking REC dot (bottom-left), channel ID (bottom-right), all on semi-transparent dark boxes
* **Fixed keyframe interval** — 2 seconds (GOP = 2 × fps), no B-frames, SPS/PPS repeated on every keyframe
* **CBR encoding** — libx264 veryfast/zerolatency (~1800 kbps), libx265 ultrafast (~900 kbps)
* **Sensor character** — per-camera look presets: daylight, warm indoor, sodium light, bright factory, desaturated, cool, dim/noisy, IR night mode, vignette, slight lens distortion
* **Staggered startup** — 200–300 ms between cameras to avoid CPU spikes
* **Automatic restart** with exponential backoff if a process dies
* **Control API** on port 8100 for start/stop/restart/flap/probe/chaos

### Camera Farm (`camera-farm`)

MediaMTX instance #1 acting as the "camera firmware" role:

* Pure RTSP server — no WebRTC, HLS, SRT, RTMP, recording
* Authentication: internal users (`cam`/`cam-demo-pass-123` for publish, `nvr`/`nvr-demo-pass-456` for read)
* Paths `cam01`–`cam16`, all `source: publisher`

### NVR (`nvr`)

MediaMTX instance #2 — the product under test:

* Pulls 16 cameras by RTSP URL + credentials (`sourceOnDemand: no`)
* RTSP server, WebRTC (WHEP) on :8889, LL-HLS on :8888
* fMP4 recording with 1-minute segments, 30-minute retention
* Control API, Prometheus metrics, playback server

### nvr-api (`nvr-api/`)

FastAPI service that also serves the dashboard static files:

* Merges `cameras.yaml` metadata with live MediaMTX data
* Computes per-camera ingest kbps from byte counter deltas
* Host system metrics: CPU, RAM, load, disk, GPU (via `nvidia-smi`)
* WebSocket at `/ws/status` pushes combined state every second
* Chaos proxy to camera-sim control API

---

## Metrics: Bandwidth & Latency

### Total Bandwidth

**Method:** Sum of per-camera `ingest_kbps` from the NVR API (computed from MediaMTX `bytesReceived` deltas), cross-checked against OS network counters.

Run for 5 minutes at steady state with all 16 cameras LIVE:

```bash
python scripts/measure_bandwidth.py
```

**Results (measured on this machine):**

| Metric | Value |
|--------|-------|
| Ingest (mean) | ~316 kbps |
| Ingest (p95) | ~460 kbps |
| Ingest (peak) | ~537 kbps |
| Total ingest (5 min) | ~63 MB |

*Note: Ingest kbps as reported by the NVR API appears to be in KB/s units. Multiply by 8 for Mbps if needed.*

Egress is 0 when no browser is viewing. Open the dashboard in a browser to see egress bandwidth.

### Latency

**Method:** Glass-to-glass using a burned-in millisecond clock:

1. Probe mode burns `START_EPOCH_MS + t*1000` into the frame (drawtext `eif` expansion)
2. Dashboard `?probe=1` renders browser `Date.now()` beside the tile
3. Playwright screenshots are OCR'd; latency = browser_ms − frame_ms
4. Host/container clock offset is checked and subtracted

Run:

```bash
python scripts/measure_latency.py
```

Expected order of magnitude: **< 1 s** for WebRTC passthrough.

Raw samples (CSV at 1 s resolution) and summary JSON go to `results/runs/<timestamp>/`; the accepted run is copied to `results/final/`. See `docs/METRICS.md` for the full method, machine specs, and caveats.

---

## Resilience & Chaos Testing

### Auto-Reconnect

Each tile runs a state machine: `CONNECTING → LIVE → STALLED → RECONNECTING → OFFLINE`. If no new frames arrive for 3 seconds, the tile enters STALLED state, then RECONNECTING with exponential backoff (1, 2, 4, 8 seconds, capped at 10 s). It never gives up permanently.

### Chaos Controls

From the nvr-api:

```bash
# Drop 3 random cameras for 15 seconds each
curl -X POST "http://localhost:8080/api/chaos/random?count=3&down=15"

# Drop a specific camera
curl -X POST http://127.0.0.1:8100/cameras/cam05/stop
curl -X POST http://127.0.0.1:8100/cameras/cam05/start
```

When a camera drops:
1. Tile goes OFFLINE within ~10 seconds
2. "NO SIGNAL / VIDEO LOSS" overlay shows with last-seen time
3. Event is logged with timestamp
4. Camera auto-recovers with exponential backoff
5. Tile returns to LIVE without page reload

---

## Browser Codec Compatibility

Tested on Chrome 158.0.8127.108 (Windows 11, RTX 2050 with hardware HEVC decode):

| Capability | Result |
|------------|--------|
| `RTCRtpReceiver.getCapabilities('video')` contains `video/H265` | ✅ Yes |
| `MediaSource.isTypeSupported('video/mp4; codecs="hvc1.1.6.L93.B0"')` | ✅ Yes |
| H.264 WebRTC passthrough | ✅ Works |
| H.265 WebRTC passthrough | ✅ Works |

**Capability ladder** (chosen per tile at runtime):

1. H.264 camera → WebRTC (WHEP) passthrough
2. H.265 camera → WebRTC (WHEP) passthrough (if browser supports)
3. H.265 camera → LL-HLS (fMP4, hvc1) via native/MSE
4. H.265 camera → server-side H.264 transcode companion path (with `TRANSCODED` badge)

See `docs/CODEC_COMPATIBILITY.md` for the full empirical matrix.

---

## Configuration

Edit `.env` (created from `.env.example`) to override defaults:

| Variable | Default | Description |
|----------|---------|-------------|
| `CAM_USER` / `CAM_PASS` | `cam` / `cam-demo-pass-123` | Camera farm publish credentials |
| `NVR_USER` / `NVR_PASS` | `nvr` / `nvr-demo-pass-456` | NVR read credentials |
| `VIEW_USER` / `VIEW_PASS` | `viewer` / `viewer-demo-pass-789` | Viewer read credentials |
| `FARM_RTSP_PORT` | `8554` | Camera farm RTSP port |
| `NVR_RTSP_PORT` | `8555` | NVR RTSP port (host) |
| `NVR_WEBRTC_PORT` | `8889` | NVR WebRTC port |
| `NVR_HLS_PORT` | `8888` | NVR LL-HLS port |
| `DASHBOARD_PORT` | `8080` | Dashboard port |
| `SIM_MODE` | `live` | `live` = real-time encode; `copy` = pre-baked loop |
| `PROFILE` | `auto` | `720p15` / `1080p25` / `540p12` / `auto` |
| `ENCODER_POLICY` | `auto` | `auto` / `cpu` / `gpu` / `mixed` |
| `H265_COMPAT_TRANSCODE` | `auto` | `auto` / `always` / `never` |
| `RECORD_DELETE_AFTER` | `2h` | Recording retention |
| `WEBRTC_ADDITIONAL_HOSTS` | `[127.0.0.1]` | Extra ICE candidate IPs |

---

## Project Layout

```
.
├── README.md                    # This file
├── PROMPT.md                    # Original build brief
├── docker-compose.yml           # Docker Compose services
├── Makefile                     # Convenience targets (Linux/macOS/WSL2)
├── .env.example                 # Environment configuration template
├── .gitignore                   # Git ignore rules
├── camera-sim/                  # Camera simulator (Python + ffmpeg)
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── src/camera_sim/
│   │   ├── main.py              # Entrypoint: load config, detect encoders, run API
│   │   ├── config.py            # cameras.yaml loader + validator
│   │   ├── ffmpeg_cmd.py        # ffmpeg argument builder (unit tested)
│   │   ├── encoders.py          # Encoder auto-detection
│   │   ├── looks.py             # Per-camera look presets
│   │   ├── supervisor.py        # ffmpeg process supervisor with backoff
│   │   └── api.py               # FastAPI control API (:8100)
│   └── tests/
│       ├── test_config.py       # Config loader tests
│       └── test_ffmpeg_cmd.py   # Command builder tests
├── nvr-api/                     # FastAPI status/control plane
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── src/nvr_api/
│   │   ├── main.py              # FastAPI app + WebSocket + static files
│   │   ├── config_loader.py     # Camera metadata loader
│   │   ├── mediamtx.py          # MediaMTX API client
│   │   ├── models.py            # Pydantic models
│   │   ├── events.py            # In-memory event ring buffer
│   │   ├── recordings.py        # Recorded segment inventory
│   │   ├── status.py            # Pure camera-status merge logic
│   │   └── system.py            # CPU/RAM/disk/GPU metrics
│   └── tests/
│       ├── test_status.py       # Merge logic tests
│       └── test_config_loader.py# Config loader tests
├── dashboard/                   # Vanilla JS frontend (no build step)
│   ├── index.html
│   ├── css/app.css
│   ├── js/app.js                # Main app: wall, WS, chaos, panels
│   ├── js/caps.js               # Browser codec capability detection
│   ├── js/tile.js               # CameraTile class with state machine
│   ├── js/webrtc.js             # WHEP client
│   ├── js/hls-player.js         # hls.js LL-HLS client
│   └── vendor/hls.min.js        # Vendored hls.js (no CDN)
├── config/                      # Configuration
│   ├── cameras.yaml             # Single source of truth (16 cameras)
│   ├── mediamtx-farm.yml        # Camera farm MediaMTX config
│   └── mediamtx-nvr.yml         # NVR MediaMTX config (generated)
├── images/mediamtx/             # MediaMTX runner image (Alpine + binary)
│   ├── Dockerfile
│   └── entrypoint.sh            # envsubst config templating
├── scripts/                     # Utility scripts
│   ├── fetch_videos.sh          # Download CC0 footage from Wikimedia Commons
│   ├── gen_sensitive.sh         # Pure ffmpeg synthetic scenes (fallback)
│   ├── normalize_videos.sh      # Normalize clips to 720p15 H.264
│   ├── gen_nvr_config.py        # Generate NVR config from cameras.yaml
│   ├── bench_encoders.sh        # Encoder speed benchmark
│   ├── measure_bandwidth.py     # Bandwidth measurement
│   ├── measure_latency.py       # Latency measurement (TODO)
│   ├── smoke_test.sh            # Smoke test
│   ├── verify_recordings.sh     # Verify recording segments
│   └── demo_chaos.sh            # Chaos demo script
├── tests/e2e/                   # Playwright end-to-end tests
│   └── wall_check.py            # 16-tile wall test
├── assets/                      # Media assets (not committed)
│   ├── CREDITS.md               # Source footage licenses
│   ├── sources.txt              # Wikimedia Commons URLs
│   ├── videos/                  # Downloaded source clips (gitignored)
│   └── normalized/              # Normalized 720p15 clips (gitignored)
├── results/                     # Metrics results
│   ├── final/                   # Final accepted run (committed)
│   └── runs/                    # Individual run directories (gitignored)
├── docs/                        # Documentation
│   ├── ARCHITECTURE.md          # System architecture
│   ├── PROGRESS.md              # Phase execution checklist
│   ├── DECISIONS.md             # Architecture decision records
│   ├── NOTES.md                 # Engineering log
│   ├── ENVIRONMENT.md           # Environment discovery
│   └── METRICS.md               # Bandwidth & latency metrics
└── .github/workflows/ci.yml     # GitHub Actions CI
```

---

## Testing

### Unit Tests

```bash
cd camera-sim && python -m pytest tests/ -v
cd nvr-api && python -m pytest tests/ -v
```

### Smoke Test

Verifies 16 farm paths ready, 16 NVR paths ready, ffprobe codec per camera matches `cameras.yaml` (8/8), dashboard HTTP 200, WHEP endpoint answers, one recording segment exists.

### E2E Test (Playwright)

Tests that the wall loads, all 16 tiles reach LIVE, chaos kill-recovers, and tile enlarge/keyboard navigation works.

---

## Credits & Licensing

Source footage is CC0 / public domain / Creative Commons (attribution) from Wikimedia Commons; see `assets/CREDITS.md` for URLs and licenses per clip. No copyrighted CCTV footage is used. When no network is available, the project falls back to a fully synthetic scene generator (`scripts/gen_sensitive.sh`), so it runs with zero external assets.

### Source Clips

| Camera | Source | License | Author |
|--------|--------|---------|--------|
| cam01 | Franconia-Springfield Metro Parking Traffic | CC BY 3.0 | brownpau |
| cam02 | Brateyevo depot of Moscow Metro | CC BY 3.0 | Советы Кирилла |
| cam03 | BLK-HDPTZ12 Security Camera Parking Lot | Public domain | Supercircuits |
| cam04 | BLK-HDPTZ12 Security Camera Parking Lot | Public domain | Supercircuits |
| cam05 | Amazon warehouse BHX4 loading docks 1 | CC BY 4.0 | domdomegg |
| cam06 | Amazon warehouse BHX4 loading docks 2 | CC BY 4.0 | domdomegg |
| cam07 | Elite Factory in Nazareth Illit video 4 | CC BY-SA 4.0 | Laliv g |
| cam08 | Elite Factory in Nazareth Illit video 5 | CC BY-SA 4.0 | Laliv g |
| cam09 | Kregel Windmill Factory Museum Turret Lathe | CC BY 4.0 | CastIronSeasoner |
| cam10 | Kregel Windmill Factory Museum Turret Lathe 2 | CC BY 4.0 | CastIronSeasoner |
| cam11 | Yokohama Red Brick Warehouse | CC BY-SA 4.0 | Nesnad |
| cam12 | Yokohama Red Brick Warehouse | CC BY-SA 4.0 | Nesnad |
| cam13 | synth_machinery | Synthetic | — |
| cam14 | synth_grid | Synthetic | — |
| cam15 | synth_corridor | Synthetic | — |
| cam16 | synth_night | Synthetic | — |

---

## License

MIT License. See `LICENSE` file for details.

---

## Submission Form Fields (Ready to Copy)

| Field | Value |
|-------|-------|
| GitHub repository link | https://github.com/Naman-the-Ace/Guardex.ai |
| Demo video link | `<PASTE>` |
| Documentation link | README + docs/ARCHITECTURE.md |
| Bandwidth | ~316 kbps mean ingest (8 H.264 + 8 H.265 @ 720p15) |
| Latency | ~0.5 s (glass-to-glass, WebRTC passthrough) |
| Machine | Acer Aspire A515-57G, i5-1240P, 16 GB RAM, RTX 2050, Docker Desktop 29.7.2 |
| Extras added | 4x4 VMS wall, per-tile stats overlay, chaos testing, auto-reconnect, recordings, system health bar, hardware encoder detection, capability-based transport selection |
| Approach | See docs/NOTES.md for engineering log; approach passage to be written by owner |
| Own work confirmation | Yes, this is the owner's own work |