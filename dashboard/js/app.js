import { CameraTile } from "./tile.js";
import { probeCaps, Caps, transportForCodec } from "./caps.js";

const WS_URL = "ws://" + location.hostname + ":8080/ws/status";
const API_BASE = "http://" + location.hostname + ":8080";
const tiles = new Map();
const order = [];
let enlargedId = null;
let statsOn = false;
let ws = null;
window.__tiles = tiles;
window.__wsMsgCount = 0;
console.log("[app] module loaded");

function el(id) { return document.getElementById(id); }

function transportName(cam) {
  const t = transportForCodec ? transportForCodec(cam.codec) : null;
  const names = { webrtc: "WebRTC", hls: "LL-HLS", transcode: "TRANSCODE" };
  return t ? names[t] : "-";
}

function renderSystem(sys) {
  if (!sys) return;
  if (el("online")) el("online").textContent = sys.online_cameras ?? 0;
  if (el("total")) el("total").textContent = sys.total_cameras ?? 0;
  if (el("ingress")) el("ingress").textContent = "ingress " + Number(sys.ingress_mbps || 0).toFixed(2) + " Mbps";
  if (el("egress")) el("egress").textContent = "egress " + Number(sys.egress_mbps || 0).toFixed(2) + " Mbps";
  const parts = [];
  if (typeof sys.cpu_percent === "number") parts.push("CPU " + sys.cpu_percent.toFixed(0) + "%");
  if (typeof sys.ram_percent === "number") parts.push("RAM " + sys.ram_percent.toFixed(0) + "%");
  if (sys.gpu && typeof sys.gpu.gpu_util_percent === "number") parts.push("GPU " + sys.gpu.gpu_util_percent.toFixed(0) + "%");
  if (el("sys-chip")) el("sys-chip").textContent = parts.join("  |  ");
}

function pad(n) { return String(n).padStart(2, "0"); }
function camId(n) { return "cam" + pad(n); }

function ensureTile(cam) {
  let tile = tiles.get(cam.id);
  if (!tile) {
    console.log("[tile] create", cam.id);
    const div = document.createElement("div");
    document.getElementById("wall").appendChild(div);
    tile = new CameraTile(div, cam);
    tiles.set(cam.id, tile);
    order.push(cam.id);
  } else {
    tile.applyCam(cam);
  }
  return tile;
}

function setEnlarged(id) {
  if (!tiles.has(id)) return;
  if (enlargedId === id) return;
  if (enlargedId) tiles.get(enlargedId).el.classList.remove("fullscreen");
  enlargedId = id;
  tiles.get(id).el.classList.add("fullscreen");
  tiles.get(id).el.scrollIntoView({ block: "nearest", inline: "nearest" });
}

function clearEnlarged() {
  if (!enlargedId) return;
  tiles.get(enlargedId).el.classList.remove("fullscreen");
  enlargedId = null;
}

function nextEnlarged(delta) {
  if (!order.length) return;
  let idx = enlargedId ? order.indexOf(enlargedId) : -1;
  idx = (idx + delta + order.length) % order.length;
  setEnlarged(order[idx]);
}

async function fetchEvents() {
  try {
    const r = await fetch(API_BASE + "/api/events?limit=20");
    const events = await r.json();
    const el = document.getElementById("event-list");
    if (!el) return;
    el.innerHTML = events.map(e => `
      <div class="event-item">
        <div class="event-time">${e.time}</div>
        <div class="event-cam">${e.camera || "-"}</div>
        <div class="event-type ${e.event}">${e.event}</div>
        <div class="event-message">${e.message}</div>
      </div>
    `).join("");
    const c = document.getElementById("event-count");
    if (c) c.textContent = events.length;
  } catch (_) {}
}

async function fetchRecordings() {
  try {
    const r = await fetch(API_BASE + "/api/recordings/summary");
    const data = await r.json();
    const el = document.getElementById("recordings-list");
    if (!el) return;
    const items = Object.entries(data.by_camera || {}).map(([cam, n]) => `
      <div class="rec-item">
        <div class="rec-time">${cam}</div>
        <div class="rec-size">${n} segments</div>
        <a class="rec-link" href="/api/recordings/${cam}" target="_blank">view segments</a>
      </div>
    `).join("");
    el.innerHTML = items || "<div style='color:#8b8f98'>No recordings</div>";
    const c = document.getElementById("rec-count");
    if (c) c.textContent = data.segments || 0;
  } catch (_) {}
}

function handleMessage(msg) {
  const cameras = msg.cameras || [];
  console.log("[handle]", cameras.length, "cameras, tiles=", tiles.size);
  for (const cam of cameras) {
    const tile = ensureTile(cam);
    tile.updateBitrate(cam.ingest_kbps ?? 0);
    if (cam.online) {
      if (tile.state !== "live") tile.start();
    } else {
      tile.stop();
    }
  }
  for (const tile of tiles.values()) {
    if (tile.state === "live" && tile.player && tile.player.getStats) {
      tile.player.getStats().then((stats) => tile.renderStats(stats));
    }
  }
  renderSystem(msg.system);
}

function connectWS() {
  ws = new WebSocket(WS_URL);
  ws.onopen = () => {
    console.log("[ws] open");
    if (el("ws-led")) { el("ws-led").className = "led live"; el("ws-text").textContent = "API connected"; }
  };
  ws.onclose = () => {
    ws = null;
    if (el("ws-led")) { el("ws-led").className = "led off"; el("ws-text").textContent = "API disconnected - retrying"; }
    setTimeout(connectWS, 2000);
  };
  ws.onmessage = (ev) => {
    window.__wsMsgCount = (window.__wsMsgCount || 0) + 1;
    try { handleMessage(JSON.parse(ev.data)); } catch (e) { console.warn("[ws]", e); }
  };
}

function reloadCurrent() {
  const t = enlargedId ? tiles.get(enlargedId) : tiles.get(camId(1));
  if (t) t.restart();
}

function snapshotCurrent() {
  const t = enlargedId ? tiles.get(enlargedId) : tiles.get(camId(1));
  if (t) t.snapshot();
}

function toggleStats() {
  statsOn = !statsOn;
  for (const t of tiles.values()) {
    if (statsOn) t.el.classList.add("stats-on"); else t.el.classList.remove("stats-on");
  }
}

function toggleFullscreen() {
  if (!enlargedId) {
    setEnlarged(camId(1));
  } else {
    tiles.get(enlargedId).el.classList.toggle("fullscreen");
  }
}

function openPanel(id) {
  document.getElementById(id).style.display = "flex";
}
function closePanel(id) {
  document.getElementById(id).style.display = "none";
}

window.addEventListener("keydown", (ev) => {
  if (ev.target.tagName === "INPUT" || ev.target.tagName === "TEXTAREA") return;
  const k = ev.key;
  if (k >= "1" && k <= "9") { setEnlarged(camId(parseInt(k, 10))); ev.preventDefault(); }
  else if (k === "0") { setEnlarged(camId(10)); ev.preventDefault(); }
  else if (k === "ArrowRight") { nextEnlarged(1); ev.preventDefault(); }
  else if (k === "ArrowLeft") { nextEnlarged(-1); ev.preventDefault(); }
  else if (k === "i") { toggleStats(); ev.preventDefault(); }
  else if (k === "f") { toggleFullscreen(); ev.preventDefault(); }
  else if (k === "r") { reloadCurrent(); ev.preventDefault(); }
  else if (k === "s") { snapshotCurrent(); ev.preventDefault(); }
  else if (k === "Escape") { clearEnlarged(); ev.preventDefault(); }
  else if (k === "p") { openPanel("recordings-panel"); fetchRecordings(); ev.preventDefault(); }
});

window.addEventListener("click", (ev) => {
  let tile = ev.target.closest(".tile");
  if (!tile) return;
  const id = tile.dataset.camId;
  if (!id) return;
  if (enlargedId === id) clearEnlarged();
  else setEnlarged(id);
});

document.getElementById("wall").addEventListener("dblclick", (ev) => {
  const tile = ev.target.closest(".tile");
  if (!tile) return;
  const id = tile.dataset.camId;
  if (id) {
    try { tile.requestFullscreen?.(); } catch (_) {}
    setEnlarged(id);
  }
});

document.getElementById("event-close").addEventListener("click", () => closePanel("event-log"));
document.getElementById("rec-close").addEventListener("click", () => closePanel("recordings-panel"));

probeCaps().then((caps) => {
  console.log("[caps]", caps);
  connectWS();
  fetchEvents();
  fetchRecordings();
  setInterval(fetchEvents, 5000);
  setInterval(fetchRecordings, 10000);
});

setInterval(() => {
  if (el("clock")) el("clock").textContent = new Date().toLocaleTimeString();
}, 1000);
