"""Recorded segment inventory, read from the recordings volume."""
from __future__ import annotations

from pathlib import Path

RECORDINGS_ROOT = Path("/recordings")


def list_recordings(cam: str | None = None, limit: int = 50) -> list[dict]:
    """List segment files, newest first, with size and playback URL."""
    out: list[dict] = []
    if cam:
        roots = [RECORDINGS_ROOT / cam]
    elif RECORDINGS_ROOT.exists():
        roots = [p for p in RECORDINGS_ROOT.iterdir() if p.is_dir()]
    else:
        roots = []
    for cam_dir in roots:
        cid = cam_dir.name
        for f in sorted(cam_dir.iterdir(), key=lambda p: p.stat().st_mtime, reverse=True):
            if not f.is_file():
                continue
            st = f.stat()
            out.append(
                {
                    "camera": cid,
                    "file": f.name,
                    "size_bytes": st.st_size,
                    "mtime": st.st_mtime,
                    "playback_url": f"http://localhost:9996/{cid}/{f.name}",
                }
            )
    out.sort(key=lambda x: x["mtime"], reverse=True)
    return out[:limit]
