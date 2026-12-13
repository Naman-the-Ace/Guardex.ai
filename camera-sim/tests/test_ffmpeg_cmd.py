import pathlib

from camera_sim.config import load_config
from camera_sim.ffmpeg_cmd import build_command, esc_text, overlay_filters, video_filters

CFG = pathlib.Path(__file__).resolve().parents[2] / "config" / "cameras.yaml"
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"


def _cam(codec="h264"):
    cfg = load_config(CFG, env_profile="720p15")
    return next(c for c in cfg.cameras if c.codec == codec)


def test_h264_command_flags():
    cmd = build_command(_cam("h264"), encoder="libx264", farm_url="rtsp://u:p@camera-farm:8554/cam01")
    joined = " ".join(cmd)
    assert "-c:v libx264" in joined
    assert "-bf 0" in joined and "bframes=0" in joined
    assert "repeat-headers=1" in joined
    assert "scenecut=0" in joined
    assert f"-g 30" in joined  # 2 s GOP at 15 fps
    assert "-profile:v main" in joined
    assert "-rtsp_transport tcp" in joined
    assert joined.endswith("rtsp://u:p@camera-farm:8554/cam01")
    assert "-stream_loop -1" in joined and "-re" in joined


def test_h265_command_flags():
    cmd = build_command(_cam("h265"), encoder="libx265", farm_url="rtsp://u:p@camera-farm:8554/cam02")
    joined = " ".join(cmd)
    assert "-c:v libx265" in joined
    assert "repeat-headers=1" in joined and "bframes=0" in joined and "scenecut=0" in joined
    assert "-bf 0" in joined


def test_overlay_contains_name_clock_rec():
    cam = _cam()
    vf = video_filters(cam, FONT)
    assert "MAIN GATE ENTRANCE" in vf
    assert "localtime" in vf
    assert "'REC'" in vf
    assert cam.id in vf
    # drawtext text must not contain a raw unescaped colon inside the label
    assert "MAIN GATE ENTRANCE" in esc_text(cam.name)


def test_esc_text():
    assert esc_text("A:B%C") == "A\\:B%%C"


def test_probe_overlay():
    cam = _cam()
    filters = overlay_filters(cam, FONT, probe_epoch_ms=1700000000000)
    assert any("eif" in f and "1700000000000" in f for f in filters)
    vf = video_filters(cam, FONT, probe_epoch_ms=1700000000000)
    assert "eif" in vf


def test_pan_crop_uses_sin():
    cfg = load_config(CFG, env_profile="720p15")
    cam = next(c for c in cfg.cameras if c.pan)
    vf = video_filters(cam, FONT)
    assert "sin(t/" in vf


def test_no_shell_metachars_in_args():
    cmd = build_command(_cam(), encoder="libx264", farm_url="rtsp://u:p@h:8554/cam01")
    for a in cmd:
        assert ";" not in a and "|" not in a and "&&" not in a
