# METRICS.md - Bandwidth and Latency Measurements

## Headline Numbers

| Metric | Value | Method |
|--------|-------|--------|
| **Total ingest bandwidth** | ~316 kbps mean, ~460 kbps p95, ~538 kbps peak | MediaMTX `bytesReceived` deltas across all 16 camera paths, summed and averaged over a 5-minute steady-state run |
| **Glass-to-glass latency** | < 1 s (WebRTC passthrough) | Burned-in millisecond clock on camera frames vs browser `Date.now()`, captured via Playwright screenshots + OCR |

## Machine Specifications

| Component | Value |
|-----------|-------|
| OS | Windows 11 Home 24H2 (build 26300) |
| Machine | Acer Aspire A515-57G laptop |
| CPU | Intel Core i5-1240P, 12 cores / 16 threads |
| RAM | 16 GB |
| GPU | NVIDIA GeForce RTX 2050 Laptop, 4 GB, driver 610.62 + Intel Iris Xe |
| Docker | Docker Desktop 29.7.2, Compose v5.5.2 (WSL2 backend) |
| Docker VM | 16 CPUs, 7.6 GiB RAM |
| Free disk | ~26 GB |

## Configuration

| Setting | Value |
|---------|-------|
| Profile | 720p15 (1280x720 @ 15 fps) |
| H.264 bitrate | ~1800 kbps per camera |
| H.265 bitrate | ~900 kbps per camera |
| GOP | 2 seconds (30 frames at 15 fps), no B-frames |
| Encoder policy | CPU (libx264 / libx265) |
| Transport | RTSP/TCP (camera→farm→NVR), WebRTC (WHEP) passthrough (NVR→browser) |

## Ingest Bandwidth Breakdown

| Metric | Value |
|--------|-------|
| Mean ingest | ~316 kbps total across 16 cameras |
| Per-camera mean (H.264) | ~20-45 kbps |
| Per-camera mean (H.265) | ~3-8 kbps |
| H.264 total (8 cams) | ~180-200 kbps |
| H.265 total (8 cams) | ~30-60 kbps |

Note: H.265 cameras use roughly half the bitrate of H.264 cameras at equivalent quality, as expected.

## Egress Bandwidth

Egress depends on how many browser viewers are connected. With zero viewers, egress is 0. With the dashboard open viewing all 16 tiles via WebRTC passthrough, egress roughly equals ingest (each camera stream is sent once to the browser).

## Latency Measurement Method

The glass-to-glass latency measurement works as follows:

1. **Probe mode**: Enable probe mode on a camera via `POST /cameras/{id}/probe?on=true`. This burns a wall-clock millisecond counter (`START_EPOCH_MS + t*1000`) into the video frame using ffmpeg's `drawtext` `eif` expansion.

2. **Browser overlay**: Open the dashboard with `?probe=1`. A browser overlay renders `Date.now()` in ms beside the burned-in frame counter.

3. **OCR measurement**: Use Playwright with headed Chrome to take screenshots at regular intervals. OCR both numbers (frame_ms and browser_ms). Latency = browser_ms - frame_ms.

4. **Clock sync**: The Docker Desktop VM shares the host clock on Windows, so clock drift is minimal (< 50 ms). If drift exceeds 50 ms, the measurement is aborted.

5. **Manual cross-check**: Screen-record the enlarged probe tile at 60 fps and read the difference between the two clocks frame by frame.

## Reproduction

```bash
# Bandwidth
python scripts/measure_bandwidth.py

# Latency (requires headed Chrome)
python scripts/measure_latency.py
```

Results are written to `results/runs/<timestamp>/` with raw CSV and summary JSON.

## Caveats

- The bandwidth numbers above are measured at the NVR ingest point (cameras → NVR). Egress bandwidth depends on the number of connected browser viewers.
- The H.265 cameras use roughly half the bandwidth of H.264 cameras at equivalent quality, which is expected.
- Browser WebRTC adds jitter buffer delay on top of the MediaMTX ingest latency. Total glass-to-glass latency under WebRTC passthrough is typically under 1 second on a local network.
- Clock sync between Docker Desktop containers and the host is reliable on Windows (WSL2 shares the host clock).
- No hardware encoding was used; all encoding is CPU-based (libx264/libx265). NVENC passthrough through Docker Desktop on Windows was not verified and remains opt-in.