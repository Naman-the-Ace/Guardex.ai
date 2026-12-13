"""Control API on :8100 - start/stop/flap/probe/chaos per camera."""
from __future__ import annotations

import logging

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from .supervisor import Supervisor

log = logging.getLogger("camera_sim.api")


class ProbeBody(BaseModel):
    on: bool = True


def create_app(sup: Supervisor, meta: dict) -> FastAPI:
    app = FastAPI(title="camera-sim control API")

    @app.get("/health")
    def health() -> dict:
        return {"status": "ok"}

    @app.get("/cameras")
    def cameras() -> dict:
        return {"profile": meta.get("profile"), "encoder_policy": meta.get("encoder_policy"),
                "encoders": meta.get("encoders"), "cameras": sup.status()}

    @app.post("/cameras/{cam_id}/stop")
    def stop(cam_id: str) -> dict:
        if cam_id not in sup.procs:
            raise HTTPException(404, f"unknown camera {cam_id}")
        sup.stop(cam_id)
        return {"id": cam_id, "stopped": True}

    @app.post("/cameras/{cam_id}/start")
    def start(cam_id: str) -> dict:
        if cam_id not in sup.procs:
            raise HTTPException(404, f"unknown camera {cam_id}")
        return {"id": cam_id, "started": sup.start(cam_id)}

    @app.post("/cameras/{cam_id}/restart")
    def restart(cam_id: str) -> dict:
        if cam_id not in sup.procs:
            raise HTTPException(404, f"unknown camera {cam_id}")
        return {"id": cam_id, "restarted": sup.restart(cam_id)}

    @app.post("/cameras/{cam_id}/flap")
    def flap(cam_id: str, down: float = 10.0) -> dict:
        if cam_id not in sup.procs:
            raise HTTPException(404, f"unknown camera {cam_id}")
        sup.flap(cam_id, down)
        return {"id": cam_id, "flap_down_s": down}

    @app.post("/cameras/{cam_id}/probe")
    def probe(cam_id: str, body: ProbeBody) -> dict:
        if cam_id not in sup.procs:
            raise HTTPException(404, f"unknown camera {cam_id}")
        sup.set_probe(cam_id, body.on)
        return {"id": cam_id, "probe": body.on}

    @app.post("/chaos/random")
    def chaos_random(count: int = 3, down: float = 15.0) -> dict:
        picked = sup.chaos_random(count, down)
        return {"flapped": picked, "down_s": down}

    return app
