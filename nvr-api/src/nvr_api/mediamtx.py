"""Client for the MediaMTX control API (v3) of the NVR instance."""
from __future__ import annotations

import logging
import time

import httpx

log = logging.getLogger("nvr_api.mediamtx")

NVR_API_URL = "http://nvr:9997"
NVR_USER = "viewer"
NVR_PASS = "viewer-demo-pass-789"


class MediaMTXClient:
    def __init__(self, base_url: str = NVR_API_URL, timeout: float = 3.0) -> None:
        self.base_url = base_url
        self.client = httpx.Client(base_url=base_url, timeout=timeout, auth=(NVR_USER, NVR_PASS))

    def paths(self) -> list[dict]:
        r = self.client.get("/v3/paths/list")
        r.raise_for_status()
        return r.json().get("items", [])

    def global_config(self) -> dict:
        r = self.client.get("/v3/config/global/get")
        r.raise_for_status()
        return r.json()

    def sessions(self) -> dict:
        """WebRTC + HLS sessions (for egress byte counters)."""
        out: dict[str, list[dict]] = {}
        try:
            r = self.client.get("/v3/webrtcsessions/list")
            if r.status_code == 200:
                out["webrtc"] = r.json().get("items", [])
        except httpx.HTTPError as e:
            log.debug("webrtc sessions unavailable: %s", e)
        try:
            r = self.client.get("/v3/hlsmuxers/list")
            if r.status_code == 200:
                out["hls"] = r.json().get("items", [])
        except httpx.HTTPError as e:
            log.debug("hls muxers unavailable: %s", e)
        return out

    def close(self) -> None:
        self.client.close()
