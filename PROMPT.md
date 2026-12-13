# PROMPT.md: Build "Mini NVR + 4x4 Live Camera Wall" end to end

(This file is the original build brief, kept verbatim. See docs/PROGRESS.md for execution status.)

## 0. Context

This is a take-home assignment from Guardex AI (Systems & Infrastructure role). The human owner is a B.Tech student. The repo will be public and reviewed by engineers who know RTSP, NVRs and VMS products. Quality bar: it must run on a fresh machine with one command, look like a real security-room VMS, and every number we report must be measured for real.

### The assignment, verbatim

THE SCENARIO
A factory has 16 CCTV cameras connected to an NVR. We want to watch all 16 live in a browser, the way a security room does.

YOUR TASK
1. Create 16 pseudo CCTV camera streams (RTSP) from any videos you like. Make them look and behave like real CCTV cameras. Use both H.264 and H.265.
2. Serve them through a media server.
3. Show all 16 streams live on a 4x4 grid in a web dashboard, like a VMS.
4. Report two simple numbers for the full system: total bandwidth used, and latency (how many seconds a frame takes to reach the screen). Tell us how you measured them; a rough method is fine.

BE CREATIVE
This is the minimum. Add whatever shows your skills: camera names and timestamps on the video, click-to-fullscreen, online/offline status, auto-reconnect when a stream drops, recording, CPU/GPU usage, hardware encoding, anything else you think a real NVR needs.

SUBMIT
Your code with a README on how to run it, a short screen recording of the 4x4 wall running, your documentation, your two metrics, and a short passage in your own words about your approach.

### Submission form fields

1. GitHub repository link (public, README explains how to run)
2. Demo video link (short screen recording of the 4x4 wall running live)
3. Documentation link (README itself is acceptable, must include architecture)
4. Bandwidth and latency (two numbers, the machine used, how measured)
5. What extra did you add (and why)
6. Approach in own words (the human writes this, the AI must NOT write it)
7. Confirmation that the solution is the owner's own work

## 1. Working rules (non-negotiable)

1. Autonomy. Do not stop to ask questions unless truly blocked. For any ambiguity, choose the most sensible default, write the decision in docs/DECISIONS.md (ADR style) and continue.
2. Verify, never assume. After every phase run the phase's verification commands and show real output. Never mark a phase done on faith.
3. No fabricated numbers. Every metric in the docs must come from a real run of the measurement scripts on this machine, stored as raw files under results/. Never claim hardware encoding, H.265 WebRTC playback, or any capability not actually observed working.
4. Pin and verify versions. Docker images and libraries pinned to explicit tags (no latest). Record exact versions in docs/ENVIRONMENT.md.
5. Small, meaningful commits. Commit at the end of each phase with a conventional-commit message. Do not push anywhere. Do not create remote repos.
6. No secrets in git. Credentials live in .env (gitignored). Ship .env.example only.
7. No large binaries in git. Video assets gitignored except tiny placeholders. Final result summaries (small JSON/CSV/PNG) under results/final/ ARE committed.
8. Licensing. Source video must be CC0 / public domain / permissive, listed in assets/CREDITS.md with URL and license. If no downloadable footage is available, use the synthetic generator. Never use copyrighted CCTV footage.
9. Honesty about AI use. The human writes the approach passage. The AI keeps a factual engineering log in docs/NOTES.md.
10. Cross-platform mindset. Primary target is `docker compose up` on Linux, macOS and Windows with Docker Desktop (WSL2). Isolate OS-specific bits behind config and document them.
11. Keep the dependency surface small: MediaMTX, FFmpeg, Python 3.12 + FastAPI, vanilla JS (ES modules) frontend with NO build step, hls.js vendored locally. No frontend frameworks, no CDN dependencies at runtime.
12. Clean, readable code, commented where reasoning is non-obvious. Type hints in Python. No dead code. No em dashes in prose written for this project.

### Progress tracking

Create docs/PROGRESS.md with a checklist of every phase. Update it after each phase. At the start of any new session, read docs/PROGRESS.md, docs/DECISIONS.md and docs/NOTES.md first.

(Sections 2-13 of the original brief define acceptance criteria, architecture, component specs, metrics methodology, testing, docs and phases 0-12. They are implemented phase by phase; status in docs/PROGRESS.md.)
