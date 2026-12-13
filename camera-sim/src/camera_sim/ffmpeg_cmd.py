"""Build the ffmpeg argument list for one camera. Pure function, unit tested.

Everything is an argv list (never a shell string). The drawtext overlay mirrors
real DVR firmware: name top-left, live clock top-right, blinking REC bottom-left,
channel id bottom-right, all on semi-transparent dark boxes.
"""
from __future__ import annotations

import time

from .config import Camera
from .looks import look_filters

DEFAULT_FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"


def esc_text(s: str) -> str:
    """Escape text for use inside a drawtext text='...' value."""
    return s.replace("%", "%%").replace(":", "\\:")


def esc_font(font: str) -> str:
    """A path colon must be escaped even inside quotes in a filtergraph."""
    return font.replace(":", "\\:")


def overlay_filters(cam: Camera, font: str, probe_epoch_ms: int | None = None) -> list[str]:
    f = esc_font(font)
    label = esc_text(f"{cam.id.upper()}  {cam.name}")
    filters = [
        f"drawtext=fontfile='{f}':text='{label}':fontcolor=white:fontsize=26:box=1:boxcolor=black@0.55:boxborderw=6:x=14:y=12",
        # live clock; note: colons inside the localtime format arg break ffmpeg's
        # expansion parser, so the time separator is a dot (see docs/NOTES.md)
        f"drawtext=fontfile='{f}':text='%{{localtime\\:%Y-%m-%d %H.%M.%S}}':fontcolor=white:fontsize=24:box=1:boxcolor=black@0.55:boxborderw=6:x=w-tw-14:y=12",
        f"drawtext=fontfile='{f}':text='REC':fontcolor=white:fontsize=20:box=1:boxcolor=red@0.75:boxborderw=6:x=14:y=h-th-12",
        f"drawtext=fontfile='{f}':text='●':fontcolor=red:fontsize=24:x=14+tw+6:y=h-th-14:enable='lt(mod(t\\,1)\\,0.6)'",
        f"drawtext=fontfile='{f}':text='{cam.id}':fontcolor=white:fontsize=18:box=1:boxcolor=black@0.55:boxborderw=5:x=w-tw-12:y=h-th-10",
    ]
    if probe_epoch_ms is not None:
        # latency probe: wall-clock ms burned in big digits, fixed position
        filters.append(
            f"drawtext=fontfile='{f}':text='%{{eif\\:{probe_epoch_ms}+t*1000\\:d}}':fontcolor=yellow:fontsize=56:box=1:boxcolor=black@0.7:boxborderw=8:x=(w-tw)/2:y=(h-th)/2"
        )
    return filters


def video_filters(cam: Camera, font: str, probe_epoch_ms: int | None = None) -> str:
    """Full -vf chain: crop/pan -> scale -> look -> overlay."""
    c = cam.crop
    if cam.pan:
        amp = max(20, c.w // 8)
        crop = f"crop=w={c.w}:h={c.h}:x='(iw-{c.w})/2+{amp}*sin(t/7)':y={c.y}"
    else:
        crop = f"crop=w={c.w}:h={c.h}:x={c.x}:y={c.y}"
    parts = [crop, f"scale={cam.width}:{cam.height}:flags=lanczos", "setsar=1"]
    parts += look_filters(cam.look)
    parts += overlay_filters(cam, font, probe_epoch_ms)
    return ",".join(parts)


def encoder_args(codec: str, cam: Camera, encoder: str) -> list[str]:
    """Codec/encoder specific args: CBR-ish, fixed GOP, no B-frames, headers
    repeated on every keyframe so late joiners decode immediately."""
    gop = cam.gop
    br = f"{cam.bitrate_kbps}k"
    if encoder == "libx264":
        return [
            "-c:v", "libx264", "-preset", "veryfast", "-tune", "zerolatency",
            "-profile:v", "main", "-pix_fmt", "yuv420p", "-threads", "1",
            "-b:v", br, "-maxrate", br, "-bufsize", "2M",
            "-x264-params", f"keyint={gop}:min-keyint={gop}:scenecut=0:bframes=0:repeat-headers=1",
            "-g", str(gop), "-bf", "0",
        ]
    if encoder == "libx265":
        return [
            "-c:v", "libx265", "-preset", "ultrafast", "-profile:v", "main",
            "-pix_fmt", "yuv420p", "-threads", "1",
            "-b:v", br, "-maxrate", br, "-bufsize", "2M",
            "-x265-params", f"keyint={gop}:min-keyint={gop}:scenecut=0:bframes=0:repeat-headers=1:log-level=error",
            "-g", str(gop), "-bf", "0",
        ]
    if encoder in ("h264_nvenc", "hevc_nvenc"):
        enc = "h264_nvenc" if codec == "h264" else "hevc_nvenc"
        return [
            "-c:v", enc, "-preset", "p1", "-tune", "ll", "-rc", "cbr",
            "-b:v", br, "-maxrate", br, "-bufsize", "2M",
            "-pix_fmt", "yuv420p", "-g", str(gop), "-bf", "0", "-forced_idr", "1",
        ]
    if encoder in ("h264_vaapi", "hevc_vaapi"):
        enc = "h264_vaapi" if codec == "h264" else "hevc_vaapi"
        return ["-vaapi_device", "/dev/dri/renderD128", "-c:v", enc, "-b:v", br, "-g", str(gop), "-bf", "0"]
    # generic fallback (qsv/amf/videotoolbox/mf): let ffmpeg defaults rule
    return ["-c:v", encoder, "-b:v", br, "-g", str(gop), "-bf", "0", "-pix_fmt", "yuv420p"]


def build_command(
    cam: Camera,
    *,
    encoder: str,
    farm_url: str,
    clip_dir: str = "/assets/normalized",
    font: str = DEFAULT_FONT,
    probe: bool = False,
    probe_epoch_ms: int | None = None,
) -> list[str]:
    """Full ffmpeg argv for publishing one camera over RTSP/TCP."""
    probe_ms = probe_epoch_ms if probe else None
    if probe and probe_epoch_ms is None:
        probe_ms = int(time.time() * 1000)
    args = [
        "ffmpeg", "-hide_banner", "-loglevel", "warning", "-stats",
        "-re", "-stream_loop", "-1",
        "-ss", str(cam.start_offset_s),
        "-i", f"{clip_dir}/{cam.source}.mp4",
        "-vf", video_filters(cam, font, probe_ms),
    ]
    args += encoder_args(cam.codec, cam, encoder)
    args += ["-an", "-f", "rtsp", "-rtsp_transport", "tcp", farm_url]
    return args


def build_copy_command(cam: Camera, *, baked_path: str, farm_url: str) -> list[str]:
    """SIM_MODE=copy: stream a pre-baked loop with -c copy (near-zero CPU)."""
    return [
        "ffmpeg", "-hide_banner", "-loglevel", "warning", "-stats",
        "-re", "-stream_loop", "-1", "-i", baked_path,
        "-c", "copy", "-an", "-f", "rtsp", "-rtsp_transport", "tcp", farm_url,
    ]
