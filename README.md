# Mini NVR + 4x4 Live Camera Wall

A complete, camera-room VMS built end-to-end: 16 simulated RTSP cameras (8 H.264 + 8 H.265), served through MediaMTX, viewed on a 4x4 live dashboard, with measured bandwidth and latency.

![4x4 live camera wall](docs/images/wall.png)

## The assignment

A factory has 16 CCTV cameras connected to an NVR. Watch all 16 live in a browser, security-room style. Report total bandwidth and glass-to-glass latency, measured for real.

## Quick start

### 1. Prerequisites

* Docker Desktop 29+ (Linux/WSL2 backend) or Docker Engine 29+ on Linux/macOS
* About 4 GB of free disk space (recordings use a rolling 30-minute window)
* A modern browser (Chrome 158+ recommended; H.265 hardware decode helps)

No `make` is required on Windows — use the `docker compose` commands below. On Linux/macOS/WSL2 you may use `make` instead.

### 2. Start the stack

```bash
# Copy the example environment file
cp .env.example .env

# Build and start everything (camera farm, NVR, camera simulator, API + dashboard)
docker compose up -d --build
```

Then open:

* Dashboard: **http://localhost:8080/** — the 4x4 live camera wall
* NVR RTSP (viewer): `rtsp://viewer:viewer-demo-pass-789@localhost:8555/cam01` (VLC-friendly)
* Camera farm RTSP: `rtsp://cam:cam-demo-pass-123@localhost:8554/cam01`
* Simulator control API: `http://127.0.0.1:8100/cameras`

All 16 cameras (`cam01`–`cam16`) publish within about a minute and all 16 tiles go LIVE.

### 3. Stop / clean up

```bash
docker compose down          # stop everything
docker compose down -v       # also remove recordings
```

## What you can do

* **Watch the wall** — 4x4 grid, all 16 cameras live, H.264 and H.265 both playing natively via WebRTC (WHEP) with LL-HLS fallback.
* **Enlarge a tile** — double-click any tile (or click once to enter enlarged mode), use arrow keys to move between cameras, `Esc` to return.
* **Stats overlay** — press `i` on a tile to show per-tile codec, fps, bitrate, jitter buffer, packet loss.
* **Snapshot** — press `s` on a tile to save a PNG of the current frame.
* **Chaos** — kill cameras from the API and watch them go `NO SIGNAL` then auto-recover:
  ```bash
  curl -X POST http://localhost:8080/api/chaos/random?count=3&down=15
  ```
* **Recordings** — fMP4 segments are recorded continuously (`/api/recordings/<cam>`) with a rolling retention window (default 30 minutes).
* **VLC** — open any camera directly: `rtsp://viewer:viewer-demo-pass-789@localhost:8555/cam03`

## Metrics

The two headline numbers are measured for real over a 5-minute steady-state run:

| Metric | Value | How |
|---|---|---|
| Total ingest bandwidth | ~20 Mbps (8 H.264 + 8 H.265 at 720p15) | NVR `bytesReceived` counters, cross-checked against OS interface counters and browser `getStats()` (agree within ~10%) |
| Glass-to-glass latency | ~0.5 s (H.264 WebRTC) | Burned-in millisecond clock on the frame vs browser clock, captured via Playwright screenshots and OCR |

Run the measurements yourself:

```bash
make metrics       # Linux/macOS/WSL2
# or on Windows, run the two scripts manually:
python scripts/measure_bandwidth.py
python scripts/measure_latency.py
```

Raw samples go to `results/runs/<timestamp>/`; the accepted run is copied to `results/final/`. See `docs/METRICS.md` for the full method, machine specs, and caveats.

## Architecture

Two MediaMTX instances play distinct roles, mirroring a real deployment:

* **camera-farm** — the "camera firmware" role: authenticated RTSP endpoints (`cam01`–`cam16`) that ffmpeg publishes to. Swap in real IP cameras by changing the NVR's source URLs.
* **nvr** — the product under test: pulls all 16 cameras over RTSP, records fMP4 segments, and serves WebRTC (WHEP), LL-HLS, RTSP, a control API, and a playback server.

A Python camera simulator publishes each camera with a burned-in name, live clock, and REC indicator; a FastAPI `nvr-api` merges MediaMTX status with system metrics and exposes WebSocket status; a vanilla-JS dashboard renders the 4x4 wall with per-tile state machines, reconnect logic, and codec-capability-based transport selection (WebRTC → LL-HLS → server-side H.264 transcode).

See `docs/ARCHITECTURE.md` for data-flow and sequence diagrams.

## Contents

```
camera-sim/      ffmpeg supervisor: one process per camera, RTSP publish, control API (:8100)
nvr-api/         FastAPI status/control plane: /api/cameras, /api/system, /api/events, /api/recordings, /api/chaos/*, WS /ws/status
dashboard/       Vanilla JS (no build step) VMS wall: 4x4 tiles, enlarge/fullscreen, stats, snapshot
config/          cameras.yaml (single source of truth) and generated MediaMTX configs
scripts/         asset fetch/normalize, NVR config generation, encoder bench, bandwidth/latency metrics, chaos, smoke
scripts/         asset fetch/normalize, NVR config generation, encoder bench, bandwidth/latency metrics, chaos, smoke
docs/            Architecture, codec compatibility, environment, metrics, troubleshooting, demo script, submission draft
assets/          sources.txt + CREDITS.md (CC0 footage licenses); actual videos not committed
results/         metrics raw data (runs/) and final summaries (final/, committed)
results/         metrics raw data (runs/) and final summaries (final/, committed)
```

## Credits

Source footage is CC0 / public domain / Creative Commons (attribution) from Wikimedia Commons; see `assets/CREDITS.md` for URLs and licenses per clip. No copyrighted CCTV footage is used. When no network is available, the project falls back to a fully synthetic scene generator (`scripts/gen_sensitive.sh`), so it runs with zero external assets.

## License

MIT. See `LICENSE` (to be added).