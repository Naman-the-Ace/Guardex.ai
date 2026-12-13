"""nvr-api: FastAPI status/control plane for the Mini NVR.

Merges cameras.yaml metadata with live MediaMTX data, exposes system metrics,
the event log, recordings inventory, and proxies chaos commands to camera-sim.
Serves the dashboard static files at /.
"""
from __future__ import annotations

import asyncio
import json
import logging
import os
import time
from pathlib import Path

import httpx
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from .config_loader import load_camera_meta
from .mediamtx import MediaMTXClient
from .models import CameraStatus, SystemStatus
from . import events
from .recordings import list_recordings
from .status import compute
from .system import cpu_percent, cpu_per_core, disk, gpu, load1, ram

log = logging.getLogger("nvr_api.main")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")

app = FastAPI(title="nvr-api")

CLIENT = MediaMTXClient()
CAMERA_META = load_camera_meta()

# last_seen per camera: last time we saw at least one track
LAST_SEEN: dict[str, str] = {}
# bytesReceived sampling for ingest kbps: id -> (t, bytes)
_BYTES_SAMPLES: dict[str, tuple[float, int]] = {}
ONLINE_SINCE: dict[str, float] = {}

# chaos targets
SIM_API_URL = "http://camera-sim:8100"


@app.get("/api/health")
async def health() -> dict:
    return {"status": "ok"}


@app.get("/api/cameras", response_model=list[CameraStatus])
async def cameras() -> list[CameraStatus]:
    items = CLIENT.paths()
    now = time.time()
    out, new_events = compute(CAMERA_META, items, now, _BYTES_SAMPLES, LAST_SEEN, ONLINE_SINCE)
    for e in new_events:
        events.add(e.camera, e.event, e.message)

    # merge camera-sim status (restarts, encoder) when reachable
    try:
        r = httpx.get(f"{SIM_API_URL}/cameras", timeout=1.5)
        if r.status_code == 200:
            sim = {c["id"]: c for c in r.json().get("cameras", [])}
            for c in out:
                s = sim.get(c.id)
                if s:
                    c.restarts = s.get("restarts", 0)
                    c.encoder = s.get("encoder")
    except httpx.HTTPError:
        pass

    return out


@app.get("/api/system", response_model=SystemStatus)
async def system() -> SystemStatus:
    cpu_p, cpu_used_gb, cpu_total_gb = 0.0, 0.0, 0.0
    ram_p, ram_used, ram_total = ram()
    disk_p, disk_used, disk_total = disk("/recordings")
    cpu_c = cpu_percent()
    core_c = cpu_per_core()
    g = gpu()

    # egress from WebRTC + HLS sessions (bytesSent counters)
    egress_bps = 0.0
    try:
        sessions = CLIENT.sessions()
        for kind, items in sessions.items():
            for it in items:
                egress_bps += it.get("bytesSent", 0) or 0
    except httpx.HTTPError:
        pass

    cam_list = await cameras()
    online = sum(1 for c in cam_list if c.online)

    return SystemStatus(
        cpu_percent=cpu_c,
        cpu_per_core=core_c,
        ram_percent=ram_p,
        ram_used_gb=round(ram_used, 2),
        ram_total_gb=round(ram_total, 2),
        load1=round(load1(), 2),
        disk_percent=disk_p,
        disk_used_gb=round(disk_used, 2),
        disk_total_gb=round(disk_total, 2),
        gpu=g,
        ingest_mbps=round(sum(c.ingest_kbps for c in cam_list) / 1024.0, 3),
        egress_mbps=round(egress_bps / 1024.0 / 1024.0, 3),
        online_cameras=online,
        total_cameras=len(cam_list),
    )


@app.get("/api/events", response_model=list[dict])
async def events_list(limit: int = 50) -> list[dict]:
    return events.recent(limit)


@app.get("/api/recordings/summary")
async def recordings_summary() -> dict:
    all_recs = list_recordings()
    by_cam: dict[str, int] = {}
    for r in all_recs:
        by_cam[r["camera"]] = by_cam.get(r["camera"], 0) + 1
    return {"segments": len(all_recs), "by_camera": by_cam}


@app.get("/api/recordings/{cam}")
async def recordings_for_camera(cam: str) -> list[dict]:
    return list_recordings(cam)


@app.post("/api/chaos/random")
async def chaos_random(count: int = 3, down: float = 15.0) -> dict:
    try:
        r = httpx.post(f"{SIM_API_URL}/chaos/random", params={"count": count, "down": down}, timeout=2.0)
        events.add(None, "chaos_start", f"drop {count} cameras {down}s")
        return r.json()
    except httpx.HTTPError as e:
        return JSONResponse(status_code=502, content={"error": f"camera-sim unreachable: {e}"})


@app.websocket("/ws/status")
async def ws_status(ws: WebSocket) -> None:
    await ws.accept()
    try:
        while True:
            payload = {
                "cameras": [c.model_dump() for c in await cameras()],
                "system": (await system()).model_dump(),
                "events": [e.model_dump() for e in events.recent(10)],
            }
            await ws.send_text(json.dumps(payload))
            await asyncio.sleep(1)
    except WebSocketDisconnect:
        pass


DASH_DIR = Path("/app/dashboard")

@app.get("/", response_model=None)
async def root() -> FileResponse | dict:
    idx = DASH_DIR / "index.html"
    if idx.exists():
        return FileResponse(idx)
    return {"message": "Mini NVR API. See /api/health"}

app.mount("/", StaticFiles(directory=str(DASH_DIR), html=True), name="dashboard")

if __name__ == "__main__":
    import uvicorn

    port = int(os.environ.get("API_PORT", "8080"))
    uvicorn.run(app, host="0.0.0.0", port=port, log_level="info")
