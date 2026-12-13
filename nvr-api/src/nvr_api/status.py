"""Pure merge of camera metadata (cameras.yaml) with live MediaMTX path data."""
from __future__ import annotations

import time
from typing import Any

from .models import CameraStatus, Event

KB = 1024.0


def compute(
    meta_list: list[dict],
    path_items: list[dict],
    now: float,
    byte_samples: dict[str, tuple[float, int]],
    last_seen: dict[str, str],
    online_since: dict[str, float],
) -> tuple[list[CameraStatus], list[Event]]:
    by_name = {i.get("name"): i for i in path_items}
    out: list[CameraStatus] = []
    new_events: list[Event] = []

    for meta in meta_list:
        cid = meta["id"]
        item = by_name.get(cid, {}) or {}
        tracks = item.get("tracks") or []
        online = bool(tracks)
        ready = bool(item.get("ready", False)) or online

        br = int(item.get("bytesReceived", 0) or 0)
        ingest_kbps = 0.0
        prev = byte_samples.get(cid)
        if prev:
            dt = now - prev[0]
            if dt > 0:
                ingest_kbps = max(0.0, (br - prev[1]) / KB / dt)
        byte_samples[cid] = (now, br)

        if online:
            last_seen[cid] = time.strftime("%Y-%m-%d %H.%M.%S", time.gmtime(now))
            if cid not in online_since:
                online_since[cid] = now
                new_events.append(
                    Event(
                        time=time.strftime("%Y-%m-%d %H.%M.%S", time.gmtime(now)),
                        camera=cid,
                        event="camera_online",
                        message=f"{meta['name']} back online",
                    )
                )
        elif cid in online_since:
            del online_since[cid]
            new_events.append(
                Event(
                    time=time.strftime("%Y-%m-%d %H.%M.%S", time.gmtime(now)),
                    camera=cid,
                    event="camera_offline",
                    message=f"{meta['name']} video loss",
                )
            )

        out.append(
            CameraStatus(
                id=cid,
                name=meta["name"],
                zone=meta["zone"],
                codec=meta["codec"],
                online=online,
                ready=ready,
                source_codec=tracks[0] if tracks else None,
                width=meta["width"],
                height=meta["height"],
                fps=meta["fps"],
                bytes_received=br,
                ingest_kbps=round(ingest_kbps, 1),
                readers=int(item.get("readerCount", 0) or 0),
                last_seen=last_seen.get(cid),
                uptime_s=round(now - online_since[cid], 1) if cid in online_since else None,
                restarts=0,
                encoder=None,
            )
        )

    return out, new_events
