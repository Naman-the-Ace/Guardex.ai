import pathlib

import pytest

from camera_sim.config import load_config

CFG = pathlib.Path(__file__).resolve().parents[2] / "config" / "cameras.yaml"


def test_load_16_cameras_8_8():
    cfg = load_config(CFG, env_profile="720p15")
    assert len(cfg.cameras) == 16
    assert sum(1 for c in cfg.cameras if c.codec == "h264") == 8
    assert sum(1 for c in cfg.cameras if c.codec == "h265") == 8
    assert [c.id for c in cfg.cameras] == [f"cam{i:02d}" for i in range(1, 17)]


def test_profile_resolution():
    cfg = load_config(CFG, env_profile="540p12")
    assert cfg.cameras[0].width == 960 and cfg.cameras[0].fps == 12
    cfg = load_config(CFG, env_profile="auto")
    assert cfg.profile == "720p15"


def test_h265_half_bitrate():
    cfg = load_config(CFG, env_profile="720p15")
    h264 = next(c for c in cfg.cameras if c.codec == "h264")
    h265 = next(c for c in cfg.cameras if c.codec == "h265")
    assert h265.bitrate_kbps < h264.bitrate_kbps / 1.5


def test_gop_is_2s():
    cfg = load_config(CFG, env_profile="720p15")
    for c in cfg.cameras:
        assert c.gop == 2 * c.fps


def test_invalid_config_rejected(tmp_path):
    import yaml
    bad = {"profiles": {"720p15": {"width": 1280, "height": 720, "fps": 15, "h264_kbps": 1800, "h265_kbps": 900, "gop_seconds": 2}},
           "cameras": [{"id": "cam01", "name": "X", "codec": "h264", "source": "s"}]}
    p = tmp_path / "c.yaml"
    p.write_text(yaml.safe_dump(bad))
    with pytest.raises(ValueError):
        load_config(p, env_profile="720p15")
