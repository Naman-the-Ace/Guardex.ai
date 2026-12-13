# NOTES.md - factual engineering log (raw material for the owner's approach passage)

Do not polish this file. Dated, concrete entries only.

## 2026-12-13 Phase 0
- Host: Acer Aspire A515-57G, Windows 11 Home 24H2 (build 26300), Intel i5-1240P (12 cores / 16 threads), 16 GB RAM, NVIDIA RTX 2050 Laptop 4 GB (driver 610.62) + Intel Iris Xe. C: has ~26 GB free.
- Docker Desktop 29.7.2, Compose v5.5.1, context desktop-linux (WSL2). Daemon was NOT running at session start; started `Docker Desktop.exe`, ready in ~15 s. VM allocation: 16 CPUs, 7.6 GiB RAM (matters for bench + retention sizing).
- Host ffmpeg 7.1.1 (gyan full build): libx264, libx265, h264/hevc_nvenc, vaapi, qsv, amf, mf all compiled in.
- Browsers: Chrome 158.0.8127.108, Edge 159.0.4402.55 (headed, real desktop). Python 3.13.5, Node 22.17.0, git 2.49.0. No `make` binary on Windows -> Makefile is for Linux/macOS/WSL2, README gives compose commands for Windows.
- MediaMTX latest stable release (GitHub API, 2026-12-13): v1.22.1, published 2026-12-02. Changelog for v1.22.1: WebRTC audio reorder-buffer crash fix only; no breaking changes. Docker Hub tags have NO `v` prefix: `bluenviron/mediamtx:1.22.1` (not v1.22.1, that 404s). Pinned digest sha256:6f34ff2cb70de9822abf090b51e9a99cebf90f763b764e2364931df9cc27219a.
- camera-sim base probe: `ubuntu:24.04` (digest sha256:168a88cc...c391) apt ffmpeg = 6.1.1-3ubuntu5 with libx264 + libx265 encoders and drawtext/noise/lenscorrection/vignette filters; python3 = 3.12.3. Chosen as camera-sim base (CPU default policy needs exactly these). nvr-api base: python:3.12-slim-bookworm (digest sha256:44cf1793...8c64).
- Repo had no commits and only empty dirs + .env.example/.gitignore/hwa-start.cmd (harness file, now gitignored). git identity already set (Guardex Dev <dev@guardex.local>).
- Bench done (host ffmpeg 7.1.1, 20 s 720p15 file input, tail speed=): libx264 veryfast 42.3x, ultrafast 41.2x; libx265 ultrafast 34.9x, superfast 37.0x; h264_nvenc 21.7x; hevc_nvenc 4.6x (RTX 2050 has one NVENC engine, HEVC at p1 only sustains 4.6x total, so 8 concurrent HEVC NVENC would drop frames - CPU default confirmed). First attempt benched testsrc2+noise as lavfi input and the noise filter (not the encoder) bottlenecked at speed 4.7x; fixed by pre-encoding the source clip to a file first. Raw: results/runs/bench_host_20261213_171702.csv.
- Decision: PROFILE=720p15 default, ENCODER_POLICY=cpu default.
