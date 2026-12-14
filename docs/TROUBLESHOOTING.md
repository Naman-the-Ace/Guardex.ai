# TROUBLESHOOTING.md - Top Issues and Fixes

## 1. Dashboard shows black tiles / no video

**Symptom**: Tiles show "NO SIGNAL" or black screens.

**Common causes and fixes:**

- **Camera simulator not running**: Check `docker ps` - `mini-nvr-sim` must be running. Check logs: `docker logs mini-nvr-sim`.
- **Camera not publishing**: Check `curl http://localhost:8100/cameras` - all cameras should show `"running": true`. If a camera is down, restart it: `curl -X POST http://localhost:8100/cameras/{id}/restart`.
- **NVR not pulling from farm**: Check `curl -s -u viewer:viewer-demo-pass-789 http://localhost:9997/v3/paths/list` - all paths should show `"online": true` and `"tracks": ["H264"]` or `["H265"]`.
- **WebRTC not connecting**: Ensure UDP port 8189 is accessible. If UDP is blocked, WebRTC falls back to TCP automatically, but this may add latency.

## 2. WebRTC tiles show black / no video

**Symptom**: Tile state is "LIVE" but no video renders.

**Fixes:**

- **Browser doesn't support H.265 WebRTC**: Chrome 158+ on Windows with hardware HEVC decode supports H.265 WebRTC. If your browser doesn't, H.265 tiles will fall back to LL-HLS or transcode.
- **UDP blocked**: WebRTC needs UDP port 8189. If blocked, TCP fallback is used but may be slower. Check `webrtcAdditionalHosts` in `config/mediamtx-nvr.yml` - it should include `127.0.0.1` and your host LAN IP.
- **Browser autostart policy**: Chrome may block autoplay. Use `--autoplay-policy=no-user-gesture-required` or interact with the page first.

## 3. High CPU usage

**Symptom**: Camera simulator uses excessive CPU.

**Causes:**

- **16 concurrent libx265 encodes**: libx265 ultrafast is CPU-intensive. If CPU is maxed out, consider:
  - Reducing profile to `540p12` in `.env`
  - Using `SIM_MODE=copy` (pre-baked loops, near-zero CPU)
  - Using GPU encoders (NVENC) - opt-in via `docker-compose.gpu.yml`
- **Staggered startup**: Cameras start with 200-300ms stagger to avoid CPU spikes. This is normal during startup.

## 4. Cameras dropping offline

**Symptom**: Cameras periodically go OFFLINE.

**Causes:**

- **RTSP timeout**: MediaMTX `readTimeout` is 30s. If ffmpeg doesn't send data for 30s, the connection is closed. This can happen if the encode falls behind.
- **Container resource limits**: Docker Desktop VM has 7.6 GiB RAM. If memory is constrained, containers may be OOM-killed.
- **CPU overload**: 16 concurrent encodes can saturate the CPU. Reduce profile or use `SIM_MODE=copy`.

## 5. WebSocket connection fails

**Symptom**: Dashboard shows "API disconnected".

**Fixes:**

- **nvr-api not running**: Check `docker ps` - `mini-nvr-api` must be running.
- **Port conflict**: Port 8080 must be available. Change `DASHBOARD_PORT` in `.env` if needed.
- **CORS issue**: WebSocket connections from `http://localhost:8080` to `ws://localhost:8080/ws/status` are same-origin, so CORS is not an issue.

## 6. `make` not found (Windows)

**Symptom**: `make: command not found`.

**Fix**: `make` is not installed on Windows by default. Use the equivalent `docker compose` commands from the README, or run make inside WSL2.

## 7. Recordings not appearing

**Symptom**: No segments in `/recordings/`.

**Fixes:**

- **Recording not enabled**: Check `config/mediamtx-nvr.yml` - `record: yes` must be set in `pathDefaults`.
- **Disk full**: Check disk space. Recordings are retained for `RECORD_DELETE_AFTER` (default 30 minutes).
- **Path not ready**: The NVR must be pulling the camera successfully before recording starts.

## 8. H.265 cameras not playing in browser

**Symptom**: H.265 tiles show black or "UNSUPPORTED".

**Fixes:**

- **Browser lacks HEVC decode**: Chrome 158+ on Windows with RTX 2050 supports H.265 WebRTC. Older browsers or headless Chromium may not.
- **Fallback to LL-HLS**: The capability ladder automatically falls back to LL-HLS for H.265 if WebRTC is not supported.
- **Fallback to transcode**: If neither WebRTC nor LL-HLS works, a server-side H.264 transcode companion path is used (with `TRANSCODED` badge).

## 9. Fresh clone fails

**Symptom**: `docker compose up` fails on a fresh clone.

**Fixes:**

- **`.env` not copied**: Run `cp .env.example .env` first.
- **Docker not running**: Start Docker Desktop.
- **Images not built**: `docker compose up -d --build` builds all images on first run.
- **Disk full**: Docker Desktop needs disk space for images and container layers.

---

## Still stuck?

Check the logs in order:

1. `docker logs mini-nvr-sim` - camera simulator
2. `docker logs mini-nvr-farm` - camera farm (MediaMTX #1)
3. `docker logs mini-nvr-nvr` - NVR (MediaMTX #2)
4. `docker logs mini-nvr-api` - nvr-api
5. Browser console (F12) - frontend errors

If all else fails, run `docker compose down -v && docker compose up -d --build` for a clean start.