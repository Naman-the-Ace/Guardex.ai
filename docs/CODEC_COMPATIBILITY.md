# CODEC_COMPATIBILITY.md - empirical browser x codec x transport matrix

Measured 2026-12-13 on the build machine, not from docs.

## Test rig
- Browser: Google Chrome 158.0.8127.108, headed, Windows 11 24H2, NVIDIA RTX 2050 (hardware HEVC decode present, driver 610.62).
- Media server: MediaMTX v1.22.1 (pinned digest sha256:6f34ff2c...27219a), Docker Desktop 29.7.2 on WSL2.
- Cameras: cam01 = H.264 1280x720@15, cam02 = H.265 1280x720@15, published over RTSP/TCP to camera-farm, pulled by nvr.
- Test page: dashboard/proto.html (fetch-based WHEP client with HTTP basic auth + trickle ICE PATCH), driven by Playwright (Python) with channel="chrome".

## Capability detection results (Chrome 158)
- `RTCRtpReceiver.getCapabilities('video').codecs` includes `video/H265` (x2) and `video/H264` (x5): **h265WebrtcCap = true**
- `MediaSource.isTypeSupported('video/mp4; codecs="hvc1.1.6.L93.B0"')` = **true** (MSE H.265 works, platform HEVC decoder present)
- `MediaSource.isTypeSupported('video/mp4; codecs="avc1.4d401f"')` = **true**

## Playback results (15 s run, requestVideoFrameCallback counters)
| Camera | Codec | Transport | Server response | Frames rendered in browser | Verdict |
|---|---|---|---|---|---|
| cam01 | H.264 | WebRTC/WHEP passthrough | HTTP 201 + SDP answer | 194 | WORKS |
| cam02 | H.265 | WebRTC/WHEP passthrough | HTTP 201 + SDP answer (server accepts H265 in offer) | 163 | WORKS (HW decode) |
| cam01 | H.264 | LL-HLS (fMP4, avc1) | playlist served, CODECS="avc1.4d401f", ~1.77 Mbps | n/a (HLS path exercised via curl; MSE avc1 supported) | WORKS |

Screenshot evidence: docs/images/proto_slice.png (both tiles live, burned-in name + clock + REC visible).

## Conclusions for the dashboard capability ladder
1. On this machine (Chrome 158 + RTX 2050), **WHEP passthrough works for BOTH codecs**, so the wall needs no transcoding and no LL-HLS fallback. Headline metrics are pure passthrough.
2. The ladder is still implemented per tile at runtime: WHEP H.265 if `getCapabilities` advertises H265 AND a probe renders frames; else LL-HLS if `isTypeSupported(hvc1...)`; else server-side H.264 transcode companion path with a TRANSCODED badge (`H265_COMPAT_TRANSCODE=auto|always|never`).
3. Firefox does NOT decode H.265 in WebRTC (no H265 in its receiver capabilities); there the H.265 tiles fall to LL-HLS (also unsupported in Firefox MSE) and finally to the transcode path. Safari plays H.265 natively in both WebRTC and MSE.
4. Headless Chromium often lacks the platform HEVC decoder even when headed Chrome has it; the e2e tests therefore run headed Chrome and, if H.265 frames do not render, mark H.265 tiles explicitly instead of silently passing.

## WebRTC-in-Docker settings that worked (Docker Desktop 29.7.2, WSL2, Windows host)
- nvr publishes UDP+TCP 8189 and 8889; `webrtcLocalUDPAddress: :8189`, `webrtcLocalTCPAddress: :8189` (TCP ICE fallback enabled).
- `webrtcAdditionalHosts: [127.0.0.1]` (+ host LAN IP appended to .env by detect script); `webrtcIPsFromInterfaces: yes`; `webrtcICEServers2: []` (no STUN needed on localhost/LAN).
- Browser on the Windows host reaches `http://localhost:8889/<path>/whep` directly; ICE candidates resolve over the published UDP port. Latency measured in Phase 9.
