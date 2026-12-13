"""Host system metrics: CPU, RAM, disk, GPU (best effort)."""
from __future__ import annotations

import subprocess

import psutil


def cpu_percent() -> float:
    return psutil.cpu_percent(interval=0.0)


def cpu_per_core() -> list[float]:
    return psutil.cpu_percent(interval=0.0, percpu=True)


def ram() -> tuple[float, float, float]:
    m = psutil.virtual_memory()
    return m.percent, m.used / (1024**3), m.total / (1024**3)


def disk(path: str = "/") -> tuple[float, float, float]:
    d = psutil.disk_usage(path)
    return d.percent, d.used / (1024**3), d.total / (1024**3)


def load1() -> float:
    return psutil.getloadavg()[0]


def gpu() -> dict | None:
    """Best-effort NVIDIA GPU stats via nvidia-smi. Absent on hosts without it."""
    try:
        out = subprocess.run(
            [
                "nvidia-smi",
                "--query-gpu=utilization.gpu,memory.used,memory.total,encoder.utilization,decoder.utilization",
                "--format=csv,noheader,nounits",
            ],
            capture_output=True,
            text=True,
            timeout=3,
        )
        if out.returncode != 0 or not out.stdout.strip():
            return None
        parts = [p.strip() for p in out.stdout.strip().split("\n")[0].split(",")]
        return {
            "gpu_util_percent": float(parts[0]),
            "mem_used_mb": float(parts[1]),
            "mem_total_mb": float(parts[2]),
            "encoder_util_percent": (
                float(parts[3]) if parts[3] not in ("", "[Not Supported]") else None
            ),
            "decoder_util_percent": (
                float(parts[4]) if parts[4] not in ("", "[Not Supported]") else None
            ),
        }
    except (FileNotFoundError, subprocess.TimeoutExpired, ValueError, IndexError):
        return None
