# ENVIRONMENT.md - measured on the build machine (2026-12-13)

## Host
| Item | Value |
|---|---|
| OS | Windows 11 Home Single Language, build 26300 (24H2) |
| Machine | Acer Aspire A515-57G laptop |
| CPU | Intel Core i5-1240P, 12 cores / 16 logical processors |
| RAM | 16,088 MB |
| GPU | NVIDIA GeForce RTX 2050 Laptop GPU, 4 GB, driver 610.62 (CUDA 13.3); Intel Iris Xe |
| Free disk (C:) | ~26.1 GB |
| Docker | Docker Desktop 29.7.2, Compose v5.5.1, context `desktop-linux` (WSL2 backend) |
| Docker VM allocation | 16 CPUs, 7.612 GiB RAM |
| Host ffmpeg | 7.1.1-full_build-www.gyan.dev (libx264, libx265, nvenc, vaapi, qsv, amf, mediafoundation all enabled) |
| Browsers | Google Chrome 158.0.8127.108, Microsoft Edge 159.0.4402.55 |
| Python | 3.13.5 (host), 3.12 in containers |
| Node | v22.17.0 (Playwright tooling only) |
| git | 2.49.0.windows.1 |
| make | NOT installed on Windows host (Makefile targets Linux/macOS/WSL2) |

## Container images (pinned by digest)
| Image | Digest |
|---|---|
| bluenviron/mediamtx:1.22.1 | sha256:6f34ff2cb70de9822abf090b51e9a99cebf90f763b764e2364931df9cc27219a |
| ubuntu:24.04 (camera-sim base; apt ffmpeg 6.1.1-3ubuntu5, python 3.12.3) | sha256:168a88cc61bdd95c8f871e3903d4e0a525e340c2b28a70dadd6d1503ecc7c391 |
| python:3.12-slim-bookworm (nvr-api base) | sha256:44cf1793efa7c7a476bb0f2cff81443f4a072c90c1cb127e2924933daa3e8c64 |

## Derived decisions
- Encoders for the simulator (ENCODER_POLICY default): CPU `libx264 -preset veryfast -tune zerolatency` and `libx265 -preset ultrafast` (x265 params keyint=GOP, scenecut=0, bframes=0, repeat-headers=1). NVENC/VAAPI/QSV/VideoToolbox are opt-in (docker-compose.gpu.yml or `make sim-native`); RTX 2050 present on host but NOT assumed inside Docker Desktop on Windows.
- Can the host sustain 16 real-time encodes? YES. Host bench (ffmpeg 7.1.1, i5-1240P, 16 threads, 20 s of 720p15 noisy clip, file input, speed= tail sample; raw CSV in results/runs/bench_host_20261213_171702.csv, gitignored per rules):
  - libx264 veryfast: speed 42.3x -> 8 concurrent H.264 use ~3 threads total
  - libx264 ultrafast: speed 41.2x
  - libx265 ultrafast: speed 34.9x -> 8 concurrent H.265 use ~4 threads total
  - libx265 superfast: speed 37.0x
  - h264_nvenc p1 (RTX 2050, host): speed 21.7x
  - hevc_nvenc p1 (RTX 2050, host): speed 4.6x (single NVENC engine; 8 concurrent HEVC would oversubscribe it, one reason GPU policy stays opt-in)
  - Decision: default PROFILE=720p15 with ENCODER_POLICY=cpu. Container rerun happens in Phase 3 via `make bench`.
- Browser H.265 decode: to be determined empirically in Phase 2 (Chrome 158 + RTX 2050 hardware HEVC decoder present). Findings -> docs/CODEC_COMPATIBILITY.md.
- Clock sync: Docker Desktop WSL2 shares the host clock; the latency script still measures host-vs-container offset and aborts if > 50 ms.
