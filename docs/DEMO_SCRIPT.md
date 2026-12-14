# DEMO_SCRIPT.md - 2-3 Minute Screen Recording Script

This is a shot list for recording the demo video. Total time: ~2-3 minutes.

## Shot 1: Bring up the stack (0:00-0:30)

```
# In terminal:
cd /path/to/Guardex.ai
cp .env.example .env
docker compose up -d --build
```

**On screen:** Show `docker compose up -d --build` running, then `docker compose ps` showing all 4 services healthy.

**Say:** "We're building the Mini NVR stack - camera farm, camera simulator, NVR media server, and the API/dashboard."

## Shot 2: The 4x4 wall comes alive (0:30-1:00)

Open http://localhost:8080 in Chrome. Watch all 16 tiles transition from CONNECTING to LIVE.

**On screen:** 16 tiles, all showing live video with burned-in names, clocks, and REC indicators. Codec badges alternate H.264/H.265.

**Say:** "All 16 cameras are live. Alternating H.264 and H.265 cameras across the grid. Each tile shows the camera name, live clock, resolution, codec, and bitrate."

## Shot 3: Stats overlay (1:00-1:30)

Hover over a tile and press `i` to show the stats overlay.

**On screen:** Tile shows decoded fps, bitrate, jitter buffer delay, packets lost, transport type (WebRTC).

**Say:** "Press 'i' for stats overlay - shows decoded frames, bitrate, jitter buffer, packet loss, and transport type. H.264 cameras use WebRTC passthrough; H.265 cameras also use WebRTC passthrough on this machine."

## Shot 4: Enlarge and navigate (1:30-2:00)

Double-click a tile to enlarge. Use arrow keys to navigate between cameras. Press `s` to save a snapshot. Press `Esc` to return.

**On screen:** Enlarged tile with fullscreen option. Arrow keys cycle through cameras. Snapshot saves PNG.

**Say:** "Double-click to enlarge. Arrow keys navigate. 's' saves a snapshot. 'Esc' returns to the wall."

## Shot 5: Chaos test (2:00-2:30)

```
curl -X POST "http://localhost:8080/api/chaos/random?count=3&down=15"
```

**On screen:** 3 cameras go OFFLINE with "NO SIGNAL" overlay. After ~10 seconds, they auto-recover and return to LIVE.

**Say:** "Chaos test - drop 3 cameras for 15 seconds. They go OFFLINE with NO SIGNAL overlay, then auto-recover without page reload."

## Shot 6: System health bar (2:30-3:00)

Show the top bar with online count, bandwidth, CPU/RAM/GPU.

**On screen:** Top bar shows "16/16 ONLINE", ingest Mbps, CPU %, RAM %, GPU %.

**Say:** "System health bar shows online count, total bandwidth, CPU/RAM/GPU usage. All 16 cameras online, ingesting about 300 kbps total."

## Optional: VLC

Open `rtsp://viewer:viewer-demo-pass-789@localhost:8555/cam03` in VLC to prove it's a genuine RTSP system.

**Say:** "It's a genuine RTSP system - you can open any camera directly in VLC."

---

## Total: ~3 minutes

**Tips:**
- Record at 1080p, 30 fps
- Keep the system clock visible
- Speak clearly and slowly
- Show the dashboard URL in the browser address bar
- Show the terminal with `docker compose up` output at the start