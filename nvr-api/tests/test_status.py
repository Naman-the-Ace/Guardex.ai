"""Unit tests for the pure camera-status merge (no media server needed)."""
from nvr_api.status import compute


def meta(cid="cam01", codec="h264"):
    return {
        "id": cid,
        "name": f"CAM {cid}",
        "zone": "z",
        "codec": codec,
        "width": 1280,
        "height": 720,
        "fps": 15,
    }


def path(cid="cam01", online=True, br=3_000_000, codec="H264", ready=True):
    item = {"name": cid, "online": online, "ready": ready, "bytesReceived": br, "readerCount": 1}
    if online:
        item["tracks"] = [codec]
    return item


def test_online_camera_merges():
    out, evs = compute([meta("cam01")], [path("cam01", br=3_000_000)], 1000.0, {}, {}, {})
    assert len(out) == 1
    c = out[0]
    assert c.online and c.ready and c.source_codec == "H264"
    assert c.bytes_received == 3_000_000
    assert c.ingest_kbps == 0.0  # first sample: no delta yet


def test_ingest_kbps_delta():
    samples = {"cam01": (999.0, 0)}
    out, _ = compute([meta("cam01")], [path("cam01", br=3_000_000)], 1000.0, samples, {}, {})
    # 3_000_000 bytes / 1 s = 2929.7 KiB/s
    assert abs(out[0].ingest_kbps - 2929.7) < 0.1


def test_offline_generates_event():
    out, evs = compute([meta("cam01")], [], 1000.0, {}, {}, {"cam01": 900.0})
    assert not out[0].online
    assert len(evs) == 1 and evs[0].event == "camera_offline"


def test_online_generates_event():
    out, evs = compute([meta("cam01")], [path("cam01")], 1000.0, {}, {}, {})
    assert out[0].online
    assert len(evs) == 1 and evs[0].event == "camera_online"


def test_hevc_track_codec():
    out, _ = compute([meta("cam02", "h265")], [path("cam02", codec="H265")], 1000.0, {}, {}, {})
    assert out[0].source_codec == "H265"
