"""Encoder auto-detection: probe candidate encoders with a 2 s test encode and
pick the first that works per codec, honouring ENCODER_POLICY.

cpu   -> libx264 / libx265 only
gpu   -> hardware encoders only (nvenc, vaapi, qsv, videotoolbox, amf, mf)
mixed -> gpu first, cpu fallback
auto  -> same as mixed, with per-encoder failure fallback (default)
"""
from __future__ import annotations

import logging
import shutil
import subprocess

log = logging.getLogger("camera_sim.encoders")

# name -> (encoder flag args for a 640x360@10 test encode, needs_gpu)
CANDIDATES: dict[str, list[tuple[str, list[str], bool]]] = {
    "h264": [
        ("h264_nvenc", ["-c:v", "h264_nvenc", "-preset", "p1", "-tune", "ll", "-rc", "cbr", "-bf", "0"], True),
        ("h264_vaapi", ["-vaapi_device", "/dev/dri/renderD128", "-c:v", "h264_vaapi", "-bf", "0"], True),
        ("h264_qsv", ["-c:v", "h264_qsv", "-preset", "veryfast", "-bf", "0"], True),
        ("h264_amf", ["-c:v", "h264_amf", "-quality", "speed", "-bf", "0"], True),
        ("h264_videotoolbox", ["-c:v", "h264_videotoolbox", "-bf", "0"], True),
        ("libx264", ["-c:v", "libx264", "-preset", "ultrafast", "-bf", "0"], False),
    ],
    "h265": [
        ("hevc_nvenc", ["-c:v", "hevc_nvenc", "-preset", "p1", "-tune", "ll", "-rc", "cbr", "-bf", "0"], True),
        ("hevc_vaapi", ["-vaapi_device", "/dev/dri/renderD128", "-c:v", "hevc_vaapi", "-bf", "0"], True),
        ("hevc_qsv", ["-c:v", "hevc_qsv", "-preset", "veryfast", "-bf", "0"], True),
        ("hevc_amf", ["-c:v", "hevc_amf", "-quality", "speed", "-bf", "0"], True),
        ("libx265", ["-c:v", "libx265", "-preset", "ultrafast", "-x265-params", "bframes=0:log-level=error"], False),
    ],
}


def _probe(name: str, enc_args: list[str]) -> bool:
    if shutil.which("ffmpeg") is None:
        return False
    cmd = [
        "ffmpeg", "-hide_banner", "-loglevel", "error",
        "-f", "lavfi", "-i", "testsrc2=size=640x360:rate=10",
        "-t", "2", *enc_args, "-pix_fmt", "yuv420p", "-an", "-f", "null", "-",
    ]
    try:
        r = subprocess.run(cmd, capture_output=True, timeout=30)
        ok = r.returncode == 0
        if not ok:
            log.debug("encoder %s failed: %s", name, r.stderr.decode(errors="replace")[-200:])
        return ok
    except (subprocess.TimeoutExpired, OSError):
        return False


def detect_encoder(codec: str, policy: str) -> tuple[str, list[str]]:
    """Return (encoder name, base encoder args) for the codec."""
    policy = (policy or "auto").lower()
    cands = CANDIDATES[codec]
    if policy == "cpu":
        order = [c for c in cands if not c[2]]
    elif policy == "gpu":
        order = [c for c in cands if c[2]]
    else:  # auto / mixed: gpu first, cpu fallback
        order = sorted(cands, key=lambda c: c[2], reverse=True)
    for name, args, _ in order:
        if _probe(name, args):
            log.info("encoder for %s: %s (policy=%s)", codec, name, policy)
            return name, args
    # last resort: let ffmpeg pick its default for the codec
    default = "libx264" if codec == "h264" else "libx265"
    log.warning("no probed encoder worked for %s, falling back to %s", codec, default)
    return default, ["-c:v", default]
