"""config_loader against the real cameras.yaml fixture."""
from nvr_api.config_loader import load_camera_meta


def test_loads_16_cameras_8_8():
    meta = load_camera_meta("config/cameras.yaml")
    assert len(meta) == 16
    assert sum(1 for c in meta if c["codec"] == "h264") == 8
    assert sum(1 for c in meta if c["codec"] == "h265") == 8
    assert [c["id"] for c in meta] == [f"cam{i:02d}" for i in range(1, 17)]
    assert all(c["width"] == 1280 and c["height"] == 720 and c["fps"] == 15 for c in meta)
