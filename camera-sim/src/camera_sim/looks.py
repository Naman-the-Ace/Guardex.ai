"""Per-camera 'look' presets: sensor/codec character like real camera firmware.

Each preset returns a list of ffmpeg video filters applied after crop/scale and
before the burned-in overlay. All presets keep a fixed framing (no cuts).
"""
from __future__ import annotations

# filter fragments; tuned to be cheap at 720p15
LOOKS: dict[str, list[str]] = {
    "daylight_wide": [
        "eq=contrast=1.06:saturation=1.06",
        "lenscorrection=k1=-0.08:k2=0.02",
        "noise=alls=2:allf=t",
    ],
    "warm_indoor": [
        "eq=brightness=0.02:contrast=1.02",
        "colorbalance=rs=0.08:gs=0.02:bs=-0.06",
        "noise=alls=3:allf=t",
    ],
    "daylight_contrast": [
        "eq=contrast=1.16:saturation=0.95",
        "noise=alls=2:allf=t",
    ],
    "daylight_blur": [
        "gblur=sigma=0.7",
        "eq=contrast=1.05",
    ],
    "sodium_indoor": [
        "eq=brightness=-0.02:contrast=1.04",
        "colorbalance=rs=0.11:gs=0.04:bs=-0.13",
        "noise=alls=3:allf=t",
    ],
    "indoor_plain": [
        "eq=brightness=0.03",
        "noise=alls=3:allf=t",
    ],
    "bright_factory": [
        "eq=brightness=0.06:contrast=1.08:saturation=1.05",
        "noise=alls=1:allf=t",
    ],
    "desat": [
        "eq=saturation=0.6:contrast=1.06",
        "noise=alls=2:allf=t",
    ],
    "cool": [
        "eq=contrast=1.05",
        "colorbalance=rs=-0.05:gs=0.0:bs=0.10",
        "noise=alls=2:allf=t",
    ],
    "dim_noisy": [
        "eq=brightness=-0.12:contrast=1.10",
        "noise=alls=8:allf=t",
    ],
    "dim_vignette": [
        "eq=brightness=-0.10:contrast=1.05",
        "vignette=PI/4.5",
        "noise=alls=5:allf=t",
    ],
    "ir_night": [
        "hue=s=0",
        "eq=brightness=-0.05+0.02*sin(t*13):contrast=1.2",
        "noise=alls=12:allf=t",
    ],
    "cool_static": [
        "eq=brightness=-0.05:contrast=1.08",
        "colorbalance=rs=-0.04:gs=0.0:bs=0.09",
        "noise=alls=2:allf=t",
    ],
    "warm_wide": [
        "eq=brightness=0.03:contrast=1.03",
        "colorbalance=rs=0.08:gs=0.01:bs=-0.08",
        "lenscorrection=k1=-0.06:k2=0.015",
        "noise=alls=3:allf=t",
    ],
    "ir_night_heavy": [
        "hue=s=0",
        "eq=brightness=-0.08+0.03*sin(t*17):contrast=1.25",
        "noise=alls=18:allf=t",
    ],
}


def look_filters(look: str) -> list[str]:
    if look not in LOOKS:
        raise ValueError(f"unknown look preset {look!r}; have {sorted(LOOKS)}")
    return list(LOOKS[look])
