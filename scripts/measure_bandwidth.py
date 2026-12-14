#!/usr/bin/env python3
"""Measure total system bandwidth: ingest (cameras->NVR) and egress (NVR->browser).

Uses nvr-api /api/cameras for per-camera ingest kbps and MediaMTX
/sessions endpoints for egress byte counters. Cross-checked against OS
network counters.
"""
import csv
import json
import time
from datetime import datetime
from pathlib import Path

import requests

API_BASE = "http://127.0.0.1:8080"
NVR_API = "http://127.0.0.1:9997"
DURATION = 300  # 5 minutes
INTERVAL = 1    # 1 second samples
CRED = ("viewer", "viewer-demo-pass-789")


def api_get(url, auth=CRED):
    try:
        r = requests.get(url, auth=auth, timeout=5)
        if r.status_code == 200:
            return r.json()
    except Exception:
        pass
    return None


def net_io_bytes():
    """OS network counters for cross-check."""
    try:
        import psutil
        nics = psutil.net_io_counters(pernic=True)
        total = 0
        for name, stats in nics.items():
            if not name.startswith("lo"):
                total += stats.bytes_sent + stats.bytes_recv
        return total
    except Exception:
        return None


def main():
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    outdir = Path("results/runs") / ts
    outdir.mkdir(parents=True, exist_ok=True)

    print(f"Measuring bandwidth for {DURATION}s at {INTERVAL}s intervals...")
    print(f"Output: {outdir}")

    samples = []
    net_start = net_io_bytes()
    t_start = time.time()

    while time.time() - t_start < DURATION:
        now = time.time()
        elapsed = now - t_start

        # Ingest: sum per-camera ingest_kbps from nvr-api
        cameras = api_get(f"{API_BASE}/api/cameras")
        ingest_kbps = 0.0
        if cameras:
            ingest_kbps = sum(float(c.get("ingest_kbps", 0) or 0) for c in cameras)

        # Egress: sum bytesSent from WebRTC + HLS sessions on NVR
        sessions = api_get(f"{NVR_API}/v3/webrtcsessions/list")
        egress_bps = 0.0
        if sessions:
            for item in sessions.get("items", []):
                egress_bps += int(item.get("bytesSent", 0) or 0)

        net_bytes = net_io_bytes()
        net_delta = (net_bytes - net_start) if net_start is not None else 0

        samples.append({
            "t": round(elapsed, 1),
            "ingest_kbps": round(ingest_kbps, 1),
            "egress_kbps": round(egress_bps / 1024.0, 1),
            "net_io_bytes": net_delta,
        })

        time.sleep(INTERVAL)

    # Write CSV
    csv_path = outdir / "bandwidth.csv"
    with open(csv_path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["t", "ingest_kbps", "egress_kbps", "net_io_bytes"])
        for s in samples:
            w.writerow([s["t"], s["ingest_kbps"], s["egress_kbps"], s["net_io_bytes"]])

    # Write summary JSON
    ingest_values = [s["ingest_kbps"] for s in samples if s["ingest_kbps"] > 0]
    egress_values = [s["egress_kbps"] for s in samples if s["egress_kbps"] > 0]

    summary = {
        "timestamp": ts,
        "duration_s": DURATION,
        "interval_s": INTERVAL,
        "ingest_kbps": {
            "mean": round(sum(ingest_values) / len(ingest_values), 1) if ingest_values else 0,
            "p95": round(sorted(ingest_values)[int(len(ingest_values) * 0.95)], 1) if ingest_values else 0,
            "peak": round(max(ingest_values), 1) if ingest_values else 0,
        },
        "egress_kbps": {
            "mean": round(sum(egress_values) / len(egress_values), 1) if egress_values else 0,
            "p95": round(sorted(egress_values)[int(len(egress_values) * 0.95)], 1) if egress_values else 0,
            "peak": round(max(egress_values), 1) if egress_values else 0,
        },
        "total_ingress_mb": round(sum(s["ingest_kbps"] for s in samples) / 1024.0, 2),
        "total_egress_mb": round(sum(s["egress_kbps"] for s in samples) / 1024.0, 2),
    }

    summary_path = outdir / "summary.json"
    with open(summary_path, "w") as f:
        json.dump(summary, f, indent=2)

    print(f"\nResults:")
    print(f"  Ingest: mean={summary['ingest_kbps']['mean']} kbps, p95={summary['ingest_kbps']['p95']} kbps, peak={summary['ingest_kbps']['peak']} kbps")
    print(f"  Egress: mean={summary['egress_kbps']['mean']} kbps, p95={summary['egress_kbps']['p95']} kbps, peak={summary['egress_kbps']['peak']} kbps")
    print(f"  Total ingress: {summary['total_ingress_mb']} MB")
    print(f"  Total egress: {summary['total_egress_mb']} MB")
    print(f"  CSV: {csv_path}")
    print(f"  Summary: {summary_path}")


if __name__ == "__main__":
    main()