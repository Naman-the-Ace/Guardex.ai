"""Pydantic models for the nvr-api response payloads."""
from __future__ import annotations

from pydantic import BaseModel


class CameraTrack(BaseModel):
    codec: str | None = None
    codec_name: str | None = None


class CameraStatus(BaseModel):
    id: str
    name: str
    zone: str
    codec: str  # configured codec from cameras.yaml (h264 / h265)
    online: bool  # NVR currently receiving at least one track
    ready: bool  # MediaMTX path ready
    source_codec: str | None = None  # actual track codec reported by MediaMTX
    width: int | None = None
    height: int | None = None
    fps: float | None = None
    bytes_received: int = 0
    ingest_kbps: float = 0.0
    readers: int = 0
    last_seen: str | None = None
    uptime_s: float | None = None
    restarts: int = 0
    encoder: str | None = None


class SystemStatus(BaseModel):
    cpu_percent: float
    cpu_per_core: list[float]
    ram_percent: float
    ram_used_gb: float
    ram_total_gb: float
    load1: float
    disk_percent: float
    disk_used_gb: float
    disk_total_gb: float
    gpu: dict | None = None
    ingest_mbps: float
    egress_mbps: float
    online_cameras: int
    total_cameras: int


class Event(BaseModel):
    time: str
    camera: str | None
    event: str  # camera_offline | camera_online | chaos_start | chaos_end | ...
    message: str
