export class HLSPlayer {
  constructor() {
    this.hls = null;
    this.video = null;
  }

  async start(video, url) {
    if (typeof window.Hls === "undefined") throw new Error("hls.js not loaded");
    this.video = video;
    const hls = new window.Hls({
      startLevel: -1,
      backBufferLength: 6,
      maxBufferLength: 20,
      maxBufferSize: 0,
      liveSyncDurationCount: 3,
      liveMaxLatencyDurationCount: 6,
      enableWebWorker: false,
      enableSoftwareAES: false,
      capLevelToPlayerSize: false,
    });
    this.hls = hls;
    hls.attachMedia(video);
    hls.on(window.Hls.Events.ERROR, (_ev, data) => {
      console.warn("[hls]", data.type, data.details, data.fatal);
      if (data.fatal) {
        if (data.details === "manifestLoadError") {
          hls.startLoad();
        } else {
          hls.destroy();
          this.hls = null;
        }
      }
    });
    hls.loadSource(url);
  }

  async getStats() {
    return [];
  }

  stop() {
    if (this.hls) {
      try { this.hls.stopLoad(); this.hls.destroy(); } catch (_) {}
      this.hls = null;
    }
    if (this.video) this.video.srcObject = null;
  }
}
