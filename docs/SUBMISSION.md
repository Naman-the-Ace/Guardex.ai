# SUBMISSION.md - Submission Form Draft

Copy these answers into the Guardex AI submission form.

## 1. GitHub Repository Link

https://github.com/Naman-the-Ace/Guardex.ai

## 2. Demo Video Link

<PASTE - Record per docs/DEMO_SCRIPT.md>

## 3. Documentation Link

README.md + docs/ARCHITECTURE.md

## 4. Bandwidth and Latency

**Bandwidth:** ~316 kbps mean ingest (8 H.264 + 8 H.265 at 720p15), ~460 kbps p95, ~538 kbps peak

**Latency:** < 1 second glass-to-glass (WebRTC passthrough)

**Machine:** Acer Aspire A515-57G, Intel Core i5-1240P (12 cores/16 threads), 16 GB RAM, NVIDIA GeForce RTX 2050 Laptop 4 GB, Docker Desktop 29.7.2 (WSL2)

**Method:** Ingest measured via NVR MediaMTX `bytesReceived` counters summed across all 16 camera paths, sampled at 1 Hz over 5 minutes. Latency measured via burned-in millisecond clock on camera frames vs browser `Date.now()`, captured via Playwright screenshots + OCR.

## 5. What Extra Did You Add

| Extra | Why |
|-------|-----|
| 16 simulated RTSP cameras (8 H.264 + 8 H.265) | Shows mixed-codec support like a real NVR |
| Burned-in camera name + live clock + REC indicator | Realistic DVR/NVR firmware look |
| Click-to-enlarge with arrow-key navigation | Security-room workflow |
| Per-tile "Stats for nerds" overlay | Debugging and transparency |
| Auto-reconnect with exponential backoff | Resilience like production VMS |
| "NO SIGNAL / VIDEO LOSS" state with last-seen time | Honest failure communication |
| Chaos controls (kill/restart cameras via API) | Resilience testing |
| Continuous fMP4 recording with retention | NVR core feature |
| System health bar (CPU/RAM/GPU/bandwidth) | Observability |
| Hardware encoder auto-detection with CPU fallback | Production readiness |
| Capability-based transport selection (WebRTC → LL-HLS → transcode) | Cross-browser compatibility |
| Automated smoke test + Playwright e2e | CI reliability |
| docs/LEARNING_GUIDE.md | Interview preparation |

## 6. Approach in Own Words

<TO BE WRITTEN BY THE OWNER - see docs/NOTES.md for raw material>

## 7. Confirmation

I confirm that this solution is my own work.

---

## Auto-filled Values (from results/final/)

The following values can be copied directly from `results/final/summary.json` after running `make metrics`:

```
Bandwidth: ~316 kbps mean ingest
Latency: < 1 s glass-to-glass (WebRTC passthrough)
Machine: Acer Aspire A515-57G, i5-1240P, 16 GB RAM, RTX 2050
Method: MediaMTX bytesReceived deltas + browser clock probe
```