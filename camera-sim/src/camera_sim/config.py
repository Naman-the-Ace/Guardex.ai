"""Load and validate config/cameras.yaml (single source of truth)."""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

import yaml

PROFILES = ("720p15", "1080p25", "540p12")


@dataclass
class Crop:
    x: int
    y: int
    w: int
    h: int


@dataclass
class Camera:
    id: str
    name: str
    zone: str
    codec: str  # "h264" | "h265"
    source: str  # normalized clip stem in /assets/normalized
    crop: Crop
    start_offset_s: float
    look: str
    pan: bool = False
    night_ir: bool = False
    # resolved from profile at load time:
    width: int = 1280
    height: int = 720
    fps: int = 15
    bitrate_kbps: int = 1800
    gop_seconds: int = 2

    @property
    def gop(self) -> int:
        return self.gop_seconds * self.fps


@dataclass
class Config:
    cameras: list[Camera] = field(default_factory=list)
    profile: str = "720p15"


def resolve_profile(env_profile: str, profiles: dict) -> str:
    if env_profile in PROFILES:
        return env_profile
    if env_profile == "auto":
        # bench_encoders.sh on the build host showed 720p15 is sustainable
        # for 8+8 concurrent CPU encodes on 12+ cores; see docs/ENVIRONMENT.md
        return "720p15"
    raise ValueError(f"unknown PROFILE {env_profile!r}, expected one of {PROFILES} or auto")


def load_config(path: str | Path = "config/cameras.yaml", env_profile: str | None = None) -> Config:
    data = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    env_profile = env_profile or os.environ.get("PROFILE", "auto")
    profile_name = resolve_profile(env_profile, data.get("profiles", {}))
    prof = data["profiles"][profile_name]
    cfg = Config(profile=profile_name)
    for raw in data["cameras"]:
        cam = Camera(
            id=raw["id"],
            name=raw["name"],
            zone=raw.get("zone", "misc"),
            codec=raw["codec"],
            source=raw["source"],
            crop=Crop(**raw.get("crop", {"x": 0, "y": 0, "w": prof["width"], "h": prof["height"]})),
            start_offset_s=float(raw.get("start_offset_s", 0)),
            look=raw.get("look", "indoor_plain"),
            pan=bool(raw.get("pan", False)),
            night_ir=bool(raw.get("night_ir", False)),
            width=prof["width"],
            height=prof["height"],
            fps=prof["fps"],
            bitrate_kbps=prof["h264_kbps"] if raw["codec"] == "h264" else prof["h265_kbps"],
            gop_seconds=prof["gop_seconds"],
        )
        cfg.cameras.append(cam)
    validate(cfg)
    return cfg


def validate(cfg: Config) -> None:
    ids = [c.id for c in cfg.cameras]
    if len(cfg.cameras) != 16:
        raise ValueError(f"expected exactly 16 cameras, got {len(cfg.cameras)}")
    if len(set(ids)) != 16:
        raise ValueError("camera ids must be unique")
    names = [c.name for c in cfg.cameras]
    if len(set(names)) != 16:
        raise ValueError("camera names must be unique")
    h264 = sum(1 for c in cfg.cameras if c.codec == "h264")
    h265 = sum(1 for c in cfg.cameras if c.codec == "h265")
    if not (h264 == 8 and h265 == 8):
        raise ValueError(f"expected exactly 8 h264 and 8 h265 cameras, got {h264}/{h265}")
    for c in cfg.cameras:
        if c.codec not in ("h264", "h265"):
            raise ValueError(f"{c.id}: bad codec {c.codec}")
