"""camera-sim entrypoint: load config, detect encoders, run supervisor + API."""
from __future__ import annotations

import logging
import os
import signal
import sys

import uvicorn

from .api import create_app
from .config import load_config
from .encoders import detect_encoder
from .supervisor import Supervisor

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
log = logging.getLogger("camera_sim.main")


def main() -> None:
    cfg_path = os.environ.get("CAMERAS_YAML", "/app/config/cameras.yaml")
    cfg = load_config(cfg_path)
    policy = os.environ.get("ENCODER_POLICY", "auto")
    encoders = {codec: detect_encoder(codec, policy)[0] for codec in ("h264", "h265")}
    cam_user = os.environ.get("CAM_USER", "cam")
    cam_pass = os.environ.get("CAM_PASS", "cam-demo-pass-123")
    farm_host = os.environ.get("FARM_HOST", "camera-farm")
    farm_port = os.environ.get("FARM_RTSP_PORT", "8554")
    font = os.environ.get("FONT_PATH", "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf")
    clip_dir = os.environ.get("CLIP_DIR", "/assets/normalized")

    sup = Supervisor(cfg, encoders, f"rtsp://{cam_user}:{cam_pass}@{farm_host}:{farm_port}", clip_dir, font)
    sup.start_all()

    meta = {"profile": cfg.profile, "encoder_policy": policy, "encoders": encoders}
    app = create_app(sup, meta)

    def _sigterm(_sig, _frame):
        log.info("SIGTERM: shutting down supervisor")
        sup.shutdown()
        sys.exit(0)

    signal.signal(signal.SIGTERM, _sigterm)
    signal.signal(signal.SIGINT, _sigterm)

    port = int(os.environ.get("SIM_API_PORT", "8100"))
    log.info("camera-sim API on :%s, %d cameras, profile=%s, encoders=%s", port, len(cfg.cameras), cfg.profile, encoders)
    uvicorn.run(app, host="0.0.0.0", port=port, log_level="warning")


if __name__ == "__main__":
    main()
