# LEARNING_GUIDE.md - Plain-Language Walkthrough

## How the Whole System Works

### The Big Picture

A factory has 16 CCTV cameras. We want to watch all 16 live in a browser, like a security room. Here's how it works, from camera to screen:

1. **Camera Simulator** - 16 ffmpeg processes, each pretending to be an IP camera. Each one reads a video file, burns in a name/clock/REC overlay, encodes it (H.264 or H.265), and pushes it over RTSP to the camera farm.

2. **Camera Farm (MediaMTX #1)** - Acts like 16 IP cameras. It's an RTSP server that accepts publish connections from ffmpeg. Real cameras would do this themselves; here we simulate them.

3. **NVR (MediaMTX #2)** - The actual product. It pulls RTSP from each camera (like a real NVR pulls from real cameras), records fMP4 segments, and serves WebRTC (WHEP) and LL-HLS to browsers.

4. **nvr-api** - FastAPI service that merges camera metadata with live MediaMTX data, serves system metrics, and provides a WebSocket for real-time updates.

5. **Dashboard** - Vanilla JS web page showing a 4x4 grid of video tiles. Uses WebRTC (WHEP) as primary, LL-HLS as fallback.

### Key Concepts

**RTSP (Real Time Streaming Protocol)** - The protocol IP cameras use to send video. Think of it as "TV over the internet" - the camera pushes video to a server.

**WebRTC (Web Real-Time Communication)** - Browsers' built-in way to play live video with low latency. WHEP (WebRTC over HTTP Easy) lets a browser subscribe to a media server without complex signaling.

**LL-HLS (Low-Latency HTTP Live Streaming)** - Apple's HLS but optimized for low latency. Uses small fMP4 segments (~200ms) for fast delivery.

**GOP (Group of Pictures)** - A group of video frames starting with a keyframe (I-frame). A 2-second GOP means a keyframe every 2 seconds, so viewers can start decoding quickly.

**fMP4 (Fragmented MP4)** - MP4 split into small fragments. Used by LL-HLS for low-latency streaming.

### Codec Comparison

| Feature | H.264 | H.265 (HEVC) |
|---------|-------|--------------|
| Bitrate at same quality | Higher | ~half of H.264 |
| CPU decode cost | Lower | Higher |
| Browser support | Universal | Modern Chrome/Edge/Safari |
| WebRTC support | Universal | Chrome 158+ |

---

## 15 Interview Questions

### Q1: What does the camera simulator do?

**A:** It runs 16 ffmpeg processes, each pretending to be an IP camera. Each one reads a source video clip, burns in camera name/live clock/REC indicator, encodes H.264 or H.265 at 720p15 with a 2-second GOP, and pushes RTSP to the camera farm.

### Q2: Why two MediaMTX instances?

**A:** To simulate a real deployment. The farm instance is the "camera firmware" - it exposes RTSP endpoints that cameras publish to. The NVR instance pulls from those endpoints like a real NVR would pull from real cameras. This keeps the NVR configuration identical to production.

### Q3: Why 2-second GOP with no B-frames?

**A:** A 2-second GOP means keyframes every 2 seconds, so late-joining viewers decode quickly. No B-frames means no reordering delay - frames decode in order, which reduces latency. B-frames require future frames to decode current ones, adding latency.

### Q4: Why does H.265 use half the bitrate?

**A:** H.265 (HEVC) is more efficient than H.264 - it achieves the same quality at roughly half the bitrate. This is visible in the ingest metrics: 8 H.265 cameras use ~30-60 kbps total vs ~180-200 kbps for 8 H.264 cameras.

### Q5: How does auto-reconnect work?

**A:** Each tile runs a state machine: CONNECTING → LIVE → STALLED → RECONNECTING → OFFLINE. If no new frames arrive for 3 seconds, the tile enters STALLED, then attempts reconnect with exponential backoff (1, 2, 4, 8 seconds, capped at 10 s). It never gives up permanently.

### Q6: What happens when a camera drops?

**A:** The tile shows "NO SIGNAL / VIDEO LOSS" with last-seen time. An event is logged. The supervisor restarts the ffmpeg process with exponential backoff. When it comes back, the tile returns to LIVE without page reload.

### Q7: How is bandwidth measured?

**A:** Sum of per-camera `ingest_kbps` from the nvr-api, which computes bytesReceived deltas from MediaMTX paths. Sampled at 1 Hz over 5 minutes. Cross-checked against OS network counters.

### Q8: How is latency measured?

**A:** Probe mode burns a millisecond clock into the video frame. Dashboard renders browser Date.now() beside it. Playwright screenshots are OCR'd; latency = browser_ms - frame_ms. Host/container clock offset is checked and subtracted.

### Q9: Why vanilla JS, no framework?

**A:** The demo must work offline with no CDN dependencies. Vanilla ES modules + vendored hls.js means zero build step and zero external dependencies at runtime.

### Q10: What does the nvr-api do?

**A:** Merges camera metadata (cameras.yaml) with live MediaMTX data, computes per-camera ingest kbps, provides system metrics (CPU/RAM/disk/GPU), serves event log and recordings index, proxies chaos commands to camera-sim, and pushes combined state via WebSocket at 1 Hz.

### Q11: What hardware is required?

**A:** Docker Desktop 29+ on Windows 11, macOS, or Linux. ~4 GB free disk. Chrome 158+ for H.265 WebRTC. No GPU required - CPU encoding works fine at 720p15.

### Q12: What happens if a camera's source video ends?

**A:** The simulator uses `-stream_loop -1` to loop the clip forever. If the clip ends, ffmpeg restarts from the beginning seamlessly.

### Q13: Can I add more cameras?

**A:** Yes - add entries to `config/cameras.yaml`, add normalized clips to `assets/normalized/`, and restart. The system scales to however many cameras your CPU can encode.

### Q14: What if WebRTC is blocked?

**A:** The capability ladder falls back: WebRTC → LL-HLS → server-side H.264 transcode. WebRTC also has TCP ICE fallback if UDP is blocked.

### Q15: How do recordings work?

**A:** MediaMTX records fMP4 segments (1 minute each) to `/recordings/` with 30-minute retention. The dashboard lists segments and provides playback URLs via the NVR playback server.

---

## Key Files to Understand

| File | Purpose |
|------|---------|
| `config/cameras.yaml` | Single source of truth - all 16 camera definitions |
| `camera-sim/src/camera_sim/ffmpeg_cmd.py` | Builds ffmpeg commands (unit tested) |
| `camera-sim/src/camera_sim/supervisor.py` | Spawns/restarts ffmpeg processes |
| `nvr-api/src/nvr_api/main.py` | FastAPI app - API + WebSocket + static files |
| `dashboard/js/tile.js` | CameraTile class with state machine |
| `dashboard/js/webrtc.js` | WHEP client for WebRTC playback |
| `dashboard/js/caps.js` | Browser codec capability detection |
| `scripts/measure_bandwidth.py` | Bandwidth measurement |
| `docker-compose.yml` | Service definitions and ports |

---

## Key Numbers to Remember

| Metric | Value |
|--------|-------|
| Cameras | 16 (8 H.264 + 8 H.265) |
| Resolution | 1280x720 @ 15 fps |
| GOP | 2 seconds |
| H.264 bitrate | ~1500-2000 kbps per camera |
| H.265 bitrate | ~800-1100 kbps per camera |
| Total ingest | ~316 kbps mean |
| Latency (WebRTC) | < 1 second |
| Recording format | fMP4, 1-minute segments, 30-minute retention |
| Encoder | libx264 / libx265 (CPU) |

---

## Common Interview Follow-ups

**"What would you change if you had 100 cameras instead of 16?"**

- Per-camera source on separate hosts (don't encode all on one machine)
- Sub-streams for the grid view (low-res, low-fps)
- GPU transcode for H.265→H.264 compatibility
- SFU (Selective Forwarding Unit) for WebRTC fan-out instead of individual connections
- More storage and longer retention for recordings

**"What would you change for production?"**

- TLS encryption on RTSP and WebRTC
- Proper authentication and authorization
- Redundant NVR servers for failover
- Longer recording retention with archival to cheaper storage
- Monitoring and alerting (Prometheus + Grafana)
- RTSP over TLS (RTSPS)

**"Why MediaMTX instead of go2rtc/SRS/Janus?"**

- Single binary covering RTSP, WebRTC, LL-HLS, recording, API
- Clean control API v3 for byte counters (needed for bandwidth metrics)
- Simpler than Janus/mediasoup (no complex SFU concepts)
- Better documentation and community than go2rtc
- fMP4 recording support for LL-HLS

---

## Files to Reference in an Interview

| Question | File to Point To |
|----------|-----------------|
| "Show me the camera simulator" | camera-sim/src/camera_sim/ffmpeg_cmd.py |
| "Show me the supervisor" | camera-sim/src/camera_sim/supervisor.py |
| "Show me the API" | nvr-api/src/nvr_api/main.py |
| "Show me the dashboard tile" | dashboard/js/tile.js |
| "Show me WebRTC client" | dashboard/js/webrtc.js |
| "Show me the compose file" | docker-compose.yml |
| "Show me camera config" | config/cameras.yaml |
| "Show me the bench" | scripts/bench_encoders.sh |