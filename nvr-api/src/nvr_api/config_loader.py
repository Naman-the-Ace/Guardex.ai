"""Load camera metadata from config/cameras.yaml (subset needed by nvr-api)."""
from __future__ import annotations

import os
from pathlib import Path

import yaml

PROFILES = {
    "720p15": {"width": 1280, "height": 720, "fps": 15},
    "1080p25": {"width": 1920, "height": 1080, "fps": 25},
    "540p12": {"width": 960, "height": 540, "fps": 12},
}


def load_camera_meta(path: str | None = None) -> list[dict]:
    path = path or os.environ.get("CAMERAS_YAML", "/app/config/cameras.yaml")
    data = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    profile = data.get("profiles", {}).get("720p15", {})
    out: list[dict] = []
    for c in data["cameras"]:
        p = PROFILES.get("720p15", profile)
        out.append(
            {
                "id": c["id"],
                "name": c["name"],
                "zone": c.get("zone", "misc"),
                "codec": c["codec"],
                "width": p["width"],
                "height": p["height"],
                "fps": p["fps"],
            }
        )
    return out
