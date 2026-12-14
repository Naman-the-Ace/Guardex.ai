export class WHEPPlayer {
  constructor(url, user, pass) {
    this.url = url;
    this.auth = "Basic " + btoa(user + ":" + pass);
    this.pc = null;
    this.video = null;
  }

  async start(video) {
    this.video = video;
    const pc = new RTCPeerConnection({ iceServers: [] });
    this.pc = pc;
    pc.addTransceiver("video", { direction: "recvonly" });

    const offer = await pc.createOffer();
    await pc.setLocalDescription(offer);

    const resp = await fetch(this.url, {
      method: "POST",
      headers: { "Content-Type": "application/sdp", Authorization: this.auth },
      body: pc.localDescription.sdp,
    });
    if (!resp.ok) throw new Error("WHEP " + resp.status + " " + resp.statusText);

    const location = new URL(resp.headers.get("Location"), this.url).href;
    await pc.setRemoteDescription({ type: "answer", sdp: await resp.text() });

    window.__webrtc = window.__webrtc || {};
    window.__webrtc[this.url] = pc;
    pc.onicecandidate = (ev) => {
      if (!ev.candidate) return;
      fetch(location, {
        method: "PATCH",
        headers: {
          "Content-Type": "application/trickle-ice-sdpfrag",
          Authorization: this.auth,
        },
        body: JSON.stringify(ev.candidate),
      }).catch(() => {});
    };

    pc.ontrack = (ev) => {
      if (ev.track.kind === "video" && ev.streams[0]) {
        this.video.srcObject = ev.streams[0];
      }
    };
    this.watchReceiver(pc);
  }

  watchReceiver(pc) {
    const loop = () => {
      if (this.video.srcObject) return;
      for (const r of pc.getReceivers()) {
        const t = r.track;
        if (t && t.kind === "video" && t.readyState === "live") {
          this.video.srcObject = new MediaStream([t]);
          return;
        }
      }
      if (pc.connectionState === "connected" || pc.connectionState === "connecting") {
        setTimeout(loop, 250);
      }
    };
    setTimeout(loop, 250);
  }

  async getStats() {
    if (!this.pc) return [];
    const report = await this.pc.getStats();
    const out = [];
    report.forEach((s) => {
      if (s.kind === "video" && s.type === "inbound-rtp") out.push(s);
    });
    return out;
  }

  stop() {
    if (this.pc) {
      try { this.pc.close(); } catch (_) {}
      this.pc = null;
    }
    if (this.video) this.video.srcObject = null;
  }
}
