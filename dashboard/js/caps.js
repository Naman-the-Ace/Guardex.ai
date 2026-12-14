export const Caps = {
  h264Webrtc: false,
  h265Webrtc: false,
  h264MSE: false,
  h265MSE: false,
  probed: false,
};

export async function probeCaps() {
  if (Caps.probed) return Caps;
  try {
    const caps = RTCRtpReceiver.getCapabilities?.("video");
    const codecs = ((caps && caps.codecs) || []).map((c) => String(c.mimeType).toLowerCase());
    Caps.h264Webrtc = codecs.includes("video/h264");
    Caps.h265Webrtc = codecs.includes("video/h265");
  } catch (_) {}
  try {
    Caps.h264MSE = MediaSource.isTypeSupported('video/mp4; codecs="avc1.4d401f"');
    Caps.h265MSE =
      MediaSource.isTypeSupported('video/mp4; codecs="hvc1.1.6.L93.B0"') ||
      MediaSource.isTypeSupported('video/mp4; codecs="hev1.1.6.L93.B0"');
  } catch (_) {}
  Caps.probed = true;
  console.log("[caps]", Caps);
  return Caps;
}

export function transportForCodec(codec) {
  if (codec === "h264") return "webrtc";
  if (codec === "h265") {
    if (Caps.h265Webrtc) return "webrtc";
    if (Caps.h265MSE) return "hls";
    return "transcode";
  }
  return null;
}
