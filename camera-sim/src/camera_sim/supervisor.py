"""Supervisor: one ffmpeg subprocess per camera, auto-restart with exponential
backoff, deliberate stop/start for chaos control, stderr stats parsing."""
from __future__ import annotations

import collections
import logging
import random
import re
import subprocess
import threading
import time

from .config import Camera, Config
from .ffmpeg_cmd import build_command

log = logging.getLogger("camera_sim.supervisor")

_STATS_RE = re.compile(r"fps=\s*([0-9.]+)\s+q=.*?bitrate=\s*([0-9.]+)kbits/s\s+speed=\s*([0-9.]+)x")


class CamProc:
    def __init__(self, cam: Camera, encoder: str, farm_base: str, clip_dir: str, font: str):
        self.cam = cam
        self.encoder = encoder
        self.farm_url = f"{farm_base.rstrip('/')}/{cam.id}"
        self.clip_dir = clip_dir
        self.font = font
        self.proc: subprocess.Popen | None = None
        self.restarts = 0
        self.started_at: float | None = None
        self.last_stderr: list[str] = []
        self.deliberate_stop = False
        self.probe = False
        self.probe_epoch_ms: int | None = None
        self.stats = {"fps": 0.0, "bitrate_kbps": 0.0, "speed": 0.0}
        self.lock = threading.Lock()

    def command(self) -> list[str]:
        return build_command(
            self.cam, encoder=self.encoder, farm_url=self.farm_url,
            clip_dir=self.clip_dir, font=self.font,
            probe=self.probe, probe_epoch_ms=self.probe_epoch_ms,
        )

    def status(self) -> dict:
        with self.lock:
            running = self.proc is not None and self.proc.poll() is None
            return {
                "id": self.cam.id, "name": self.cam.name, "codec": self.cam.codec,
                "running": running, "deliberate_stop": self.deliberate_stop,
                "pid": self.proc.pid if running else None,
                "encoder": self.encoder, "restarts": self.restarts,
                "uptime_s": round(time.time() - self.started_at, 1) if self.started_at and running else 0,
                "fps": self.stats["fps"], "speed": self.stats["speed"],
                "bitrate_kbps": self.stats["bitrate_kbps"],
                "probe": self.probe,
            }


class Supervisor:
    def __init__(self, cfg: Config, encoders: dict[str, str], farm_url: str,
                 clip_dir: str = "/assets/normalized", font: str = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
                 stagger_s: float = 0.25):
        self.cfg = cfg
        self.farm_url = farm_url
        self.clip_dir = clip_dir
        self.font = font
        self.stagger_s = stagger_s
        self.procs: dict[str, CamProc] = {}
        for cam in cfg.cameras:
            self.procs[cam.id] = CamProc(cam, encoders[cam.codec], farm_url, clip_dir, font)
        self._stop_event = threading.Event()

    def start_all(self) -> None:
        t = threading.Thread(target=self._start_all_worker, daemon=True)
        t.start()

    def _start_all_worker(self) -> None:
        for cam in self.cfg.cameras:
            if self._stop_event.is_set():
                return
            self._spawn(self.procs[cam.id])
            time.sleep(self.stagger_s)

    def _spawn(self, cp: CamProc) -> None:
        cmd = cp.command()
        log.info("spawn %s: %s", cp.cam.id, " ".join(cmd[:6]) + " ...")
        with cp.lock:
            cp.proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
            cp.started_at = time.time()
            cp.deliberate_stop = False
        threading.Thread(target=self._monitor, args=(cp,), daemon=True).start()
        threading.Thread(target=self._read_stats, args=(cp,), daemon=True).start()

    def _read_stats(self, cp: CamProc) -> None:
        assert cp.proc and cp.proc.stderr
        tail = collections.deque(maxlen=40)
        for line in cp.proc.stderr:
            tail.append(line.rstrip())
            m = _STATS_RE.search(line)
            if m:
                with cp.lock:
                    cp.stats = {"fps": float(m.group(1)), "bitrate_kbps": float(m.group(2)), "speed": float(m.group(3))}
        cp.last_stderr = list(tail)

    def _monitor(self, cp: CamProc) -> None:
        assert cp.proc
        rc = cp.proc.wait()
        with cp.lock:
            crashed = not cp.deliberate_stop
            cp.stderr_tail = getattr(cp, "last_stderr", [])
        if crashed and not self._stop_event.is_set():
            cp.restarts += 1
            backoff = min(2 ** min(cp.restarts, 4), 16)
            log.warning(
                "%s exited rc=%s, restarting in %ss (restart #%s)\n  stderr: %s",
                cp.cam.id,
                rc,
                backoff,
                cp.restarts,
                " | ".join(cp.stderr_tail[-5:]),
            )
            time.sleep(backoff)
            if not self._stop_event.is_set():
                self._spawn(cp)
        else:
            log.info("%s stopped (rc=%s, deliberate=%s)", cp.cam.id, rc, not crashed)

    def stop(self, cam_id: str, deliberate: bool = True) -> bool:
        cp = self.procs[cam_id]
        with cp.lock:
            cp.deliberate_stop = deliberate
            if cp.proc and cp.proc.poll() is None:
                cp.proc.terminate()
                return True
        return False

    def start(self, cam_id: str) -> bool:
        cp = self.procs[cam_id]
        with cp.lock:
            if cp.proc and cp.proc.poll() is None:
                return False
        self._spawn(cp)
        return True

    def restart(self, cam_id: str) -> bool:
        self.stop(cam_id)
        time.sleep(0.5)
        return self.start(cam_id)

    def flap(self, cam_id: str, down_s: float) -> None:
        self.stop(cam_id)
        def _back():
            time.sleep(down_s)
            self.start(cam_id)
        threading.Thread(target=_back, daemon=True).start()

    def set_probe(self, cam_id: str, on: bool) -> None:
        cp = self.procs[cam_id]
        cp.probe = on
        cp.probe_epoch_ms = int(time.time() * 1000) if on else None
        self.restart(cam_id)

    def chaos_random(self, count: int, down_s: float) -> list[str]:
        ids = [c.id for c in self.cfg.cameras]
        picked = random.sample(ids, min(count, len(ids)))
        for cid in picked:
            self.flap(cid, down_s)
        return picked

    def status(self) -> list[dict]:
        return [self.procs[c.id].status() for c in self.cfg.cameras]

    def shutdown(self) -> None:
        self._stop_event.set()
        for cp in self.procs.values():
            self.stop(cp.cam.id)
