// Audio recording with MediaRecorder (works in the Android WebView once RECORD_AUDIO is granted).
const PREFERRED_MIME_TYPES = ["audio/webm;codecs=opus", "audio/webm", "audio/mp4", "audio/ogg;codecs=opus"];

export class Recorder {
  constructor() {
    this.mediaRecorder = null;
    this.stream = null;
    this.chunks = [];
    this.startedAt = 0;
    this.mime = "";
  }

  get isRecording() {
    return !!this.mediaRecorder && this.mediaRecorder.state === "recording";
  }

  get elapsedSec() {
    return this.startedAt ? Math.floor((Date.now() - this.startedAt) / 1000) : 0;
  }

  async start() {
    if (!navigator.mediaDevices || !window.MediaRecorder) {
      throw new Error("Audio recording isn't supported on this device.");
    }
    this.stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    this.mime = PREFERRED_MIME_TYPES.find((m) => MediaRecorder.isTypeSupported(m)) || "";
    this.mediaRecorder = new MediaRecorder(this.stream, this.mime ? { mimeType: this.mime } : undefined);
    this.chunks = [];
    this.mediaRecorder.ondataavailable = (e) => {
      if (e.data && e.data.size) this.chunks.push(e.data);
    };
    this.mediaRecorder.start(1000);
    this.startedAt = Date.now();
  }

  stop() {
    return new Promise((resolve) => {
      if (!this.mediaRecorder) return resolve(null);
      const duration = this.elapsedSec;
      this.mediaRecorder.onstop = () => {
        const type = this.mediaRecorder.mimeType || this.mime || "audio/webm";
        const blob = new Blob(this.chunks, { type });
        this.cleanup();
        resolve({ blob, mime: type, duration });
      };
      this.mediaRecorder.stop();
    });
  }

  cancel() {
    if (this.mediaRecorder && this.mediaRecorder.state !== "inactive") {
      this.mediaRecorder.onstop = null;
      this.mediaRecorder.stop();
    }
    this.cleanup();
  }

  cleanup() {
    if (this.stream) this.stream.getTracks().forEach((t) => t.stop());
    this.stream = null;
    this.mediaRecorder = null;
    this.chunks = [];
    this.startedAt = 0;
  }
}

export function extForMime(mime) {
  if (!mime) return "webm";
  if (mime.includes("mp4")) return "m4a";
  if (mime.includes("ogg")) return "ogg";
  return "webm";
}
