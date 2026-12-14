import { WHEPPlayer } from "./webrtc.js";
import { HLSPlayer } from "./hls-player.js";
import { transportForCodec } from "./caps.js";

const WHEP_BASE = "http://" + location.hostname + ":8889";
const HLS_BASE = "http://" + location.hostname + ":8888";
const WHEP_USER = "viewer";
const WHEP_PASS = "viewer-demo-pass-789";

// How long without a new rendered frame before we declare the tile stalled.
const STALLED_MS = 3000;

export class CameraTile {
  constructor(el, cam) {
    this.el = el;
    this.cam = cam;
    this.player = null;
    this.state = "init"; // init | connecting | live | stalled | offline
    this.frameRaf = null;
    this.lastFrameMs = 0;
    this.backoff = 0;
    this.retryTimer = null;
    this.deliberateStop = false;
    this.statsOn = false;

    this.buildDOM();
    this.applyCam(cam);
  }

  buildDOM() {
    this.el.className = "tile offline";
    this.el.innerHTML = `
      <video muted autoplay playsinline playsinline></video>
      <div class="tile-head">
        <div class="tile-name"></div>
        <div class="tile-kbps"></div>
        <div class="tile-chip"></div>
      </div>
      <div class="tile-foot">
        <div class="tile-rec"><span class="tile-dot"></span>REC</div>
        <div class="tile-id"></div>
      </div>
      <div class="tile-led off"></div>
      <div class="overlay"><b>NO SIGNAL</b><small>video loss - last seen <span id="ls"></span></small></div>
      <div class="fullscreen-hint">double-click to enlarge</div>
      <div class="stats"></div>
    `;
    this.video = this.el.querySelector("video");
    this.nameEl = this.el.querySelector(".tile-name");
    this.kbpsEl = this.el.querySelector(".tile-kbps");
    this.chipEl = this.el.querySelector(".tile-chip");
    this.recEl = this.el.querySelector(".tile-rec");
    this.idEl = this.el.querySelector(".tile-id");
    this.ledEl = this.el.querySelector(".tile-led");
    this.overlay = this.el.querySelector(".overlay");
    this.lsEl = this.el.querySelector("#ls");
    this.statsEl = this.el.querySelector(".stats");
  }

  applyCam(cam) {
    this.el.dataset.camId = cam.id;
    this.cam = cam;
    this.nameEl.textContent = cam.id.toUpperCase() + "  " + cam.name;
    this.idEl.textContent = cam.id;
    const isH265 = cam.codec === "h265";
    this.chipEl.textContent =
      (cam.sourceCodec || cam.codec.toUpperCase()) +
      "  " +
      cam.width +
      "x" +
      cam.height +
      "@" +
      cam.fps;
    this.chipEl.className = "tile-chip " + (isH265 ? "h265" : "h264");
    if (cam.online) {
      this.lsEl.textContent = new Date().toLocaleTimeString();
      this.recEl.style.display = "flex";
    } else {
      this.recEl.style.display = "none";
    }
    this.statsEl.textContent = "";
  }

  setState(state) {
    if (this.state === state) return;
    this.state = state;
    this.el.classList.remove("live", "stalled", "offline", "connecting");
    this.el.classList.add(state);
    this.ledEl.className = "tile-led off";
    if (state === "live") {
      this.ledEl.className = "tile-led live";
      this.overlay.style.display = "none";
      this.recEl.style.display = "flex";
    } else if (state === "offline") {
      this.ledEl.className = "tile-led off";
      this.overlay.style.display = "flex";
      this.overlay.querySelector("b").textContent = "NO SIGNAL";
      this.recEl.style.display = "none";
    } else if (state === "stalled") {
      this.ledEl.className = "tile-led stale";
      this.overlay.style.display = "flex";
      this.overlay.querySelector("b").textContent = "STALLED";
    } else if (state === "connecting") {
      this.overlay.style.display = "flex";
      this.overlay.querySelector("b").textContent = "CONNECTING";
    }
  }

  async start() {
    if (this.player) return;
    if (this.deliberateStop) return;
    const t = transportForCodec(this.cam.codec);
    if (!t) {
      this.setState("offline");
      this.overlay.querySelector("b").textContent = "UNSUPPORTED";
      return;
    }
    this.setState("connecting");
    this.lastFrameMs = 0;
    let player;
    if (t === "webrtc") {
      player = new WHEPPlayer(`${WHEP_BASE}/${this.cam.id}/whep`, WHEP_USER, WHEP_PASS);
    } else {
      player = new HLSPlayer();
      await player.start(this.video, `${HLS_BASE}/${this.cam.id}/index.m3u8`);
      this.setState("live");
      this.watch();
      this.player = player;
      return;
    }
    try {
      await player.start(this.video);
      this.setState("live");
      this.watch();
      this.player = player;
    } catch (e) {
      console.warn("[tile]", this.cam.id, "start failed", e);
      player.stop();
      this.scheduleRetry();
    }
  }

  stop() {
    this.deliberateStop = true;
    if (this.retryTimer) { clearTimeout(this.retryTimer); this.retryTimer = null; }
    this.cancelRaf();
    if (this.player) { this.player.stop(); this.player = null; }
    this.video.srcObject = null;
    this.setState("offline");
  }

  restart() {
    this.deliberateStop = false;
    this.stop();
    this.start();
  }

  scheduleRetry() {
    this.backoff = Math.min(this.backoff === 0 ? 1 : this.backoff * 2, 10);
    this.setState("offline");
    this.retryTimer = setTimeout(() => {
      this.retryTimer = null;
      this.restart();
    }, this.backoff * 1000);
  }

  cancelRaf() {
    if (this.frameRaf !== null) {
      cancelAnimationFrame(this.frameRaf);
      this.frameRaf = null;
    }
  }

  watch() {
    this.cancelRaf();
    const loop = () => {
      this.frameRaf = requestAnimationFrame(loop);
      const now = Date.now();
      if (this.video.readyState >= 2) this.lastFrameMs = now;
      if (now - this.lastFrameMs > STALLED_MS && this.lastFrameMs > 0) {
        this.cancelRaf();
        this.setState("stalled");
        this.scheduleRetry();
        return;
      }
    };
    this.frameRaf = requestAnimationFrame(loop);
  }

  updateBitrate(kbps) {
    this.kbpsEl.textContent = kbps > 0 ? (kbps / 1000).toFixed(1) + " Mbps" : "";
  }

  renderStats(stats) {
    let lines = [];
    for (const s of stats) {
      if (s.framesDecoded !== undefined) lines.push("dec " + s.framesDecoded);
      if (s.bytesReceived !== undefined) lines.push("rx " + (s.bytesReceived / 1000 / 1000).toFixed(2) + " MB");
      if (s.jitterBufferDelay !== undefined) lines.push("jb " + (s.jitterBufferDelay * 1000).toFixed(0) + " ms");
      if (s.packetsLost !== undefined) lines.push("lost " + s.packetsLost);
    }
    lines.push("transport " + transportForCodec(this.cam.codec));
    this.statsEl.textContent = lines.join("  |  ");
  }

  async snapshot() {
    if (this.video.readyState < 2) return;
    const c = document.createElement("canvas");
    c.width = this.video.videoWidth || 1280;
    c.height = this.video.videoHeight || 720;
    c.getContext("2d").drawImage(this.video, 0, 0);
    const name = this.cam.id + "_" + new Date().toISOString().replace(/[:.]/g, "-") + ".png";
    c.toBlob((blob) => {
      const a = document.createElement("a");
      a.href = URL.createObjectURL(blob);
      a.download = name;
      a.click();
      URL.revokeObjectURL(a.href);
    }, "image/png");
  }

  loadCam(cam) {
    this.stop();
    this.el.className = "tile offline";
    this.applyCam(cam);
    this.start();
  }
}
