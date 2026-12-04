// Positions and playing events describe the browser transport. They do not measure human hearing.
window.BlindPlayback = class BlindPlayback {
  constructor({onState, onProgress, onComplete, readSource = BlindPlayback.fetchSource}) {
    this.onState = onState;
    this.onProgress = onProgress;
    this.onComplete = onComplete;
    this.readSource = readSource;
    this.attempts = [];
    this.playbackCount = 0;
    this.active = null;
  }

  static async fetchSource(source, signal) {
    const response = await fetch(source, {signal, cache: "no-store"});
    if (!response.ok) {
      const error = new Error("HTTP " + response.status);
      error.reason = "http_" + response.status;
      throw error;
    }
    return response.arrayBuffer();
  }

  async play({cue, track, source, source_sha256 = null, after_reveal, after_any_reveal}, durationSeconds) {
    this.stop();
    const audio = new Audio();
    const entry = {
      seq: this.attempts.length + 1,
      playback_seq: null,
      cue, track, source, source_sha256, after_reveal, after_any_reveal,
      received_sha256: null,
      source_verified: false,
      failure_reason: null,
      duration_seconds: durationSeconds,
      position_seconds: 0,
      status: "loading"
    };
    this.attempts.push(entry);
    const attempt = {audio, entry, controller: new AbortController(), blobURL: null};
    this.active = attempt;

    const isCurrent = () => this.active?.audio === audio;
    audio.addEventListener("playing", () => {
      if (!isCurrent()) return;
      if (entry.playback_seq === null) entry.playback_seq = ++this.playbackCount;
      entry.status = "playing";
      this.onState("playing", track);
    });
    audio.addEventListener("timeupdate", () => {
      if (isCurrent()) this.onProgress(this.recordPosition());
    });
    audio.addEventListener("ended", () => {
      if (!isCurrent()) return;
      this.finish("ended");
      this.onProgress(entry.position_seconds);
      this.onState("ended", track);
      this.onComplete(cue, track);
    });
    const failed = reason => {
      if (!isCurrent()) return;
      entry.failure_reason = reason;
      this.finish("failed");
      this.onState("failed", track, reason);
    };
    audio.addEventListener("error", () => failed("decode_error"));
    this.onProgress(0);
    this.onState("loading", track);
    if (!/^[a-f0-9]{64}$/.test(source_sha256)) return failed("invalid_expected_sha256");
    if (!globalThis.crypto?.subtle) return failed("sha256_unavailable");
    let bytes;
    try {
      bytes = await this.readSource(source, attempt.controller.signal);
    } catch (error) {
      return failed(error?.reason || "read_error");
    }
    if (!isCurrent()) return;
    let verifiedMedia;
    try {
      // Snapshot the bytes before yielding; Web Crypto and Blob both take a copy on entry.
      verifiedMedia = new Blob([bytes], {type: "audio/flac"});
      const hash = await crypto.subtle.digest("SHA-256", bytes);
      if (!isCurrent()) return;
      entry.received_sha256 = Array.from(new Uint8Array(hash), b => b.toString(16).padStart(2, "0")).join("");
    } catch {
      return failed("digest_error");
    }
    if (entry.received_sha256 !== source_sha256) return failed("hash_mismatch");
    entry.source_verified = true;
    // Decode precisely the bytes verified above, including when a host reader supplies a local file.
    attempt.blobURL = URL.createObjectURL(verifiedMedia);
    audio.src = attempt.blobURL;
    try {
      await audio.play();
    } catch (error) {
      failed(error.name === "NotAllowedError" ? "playback_blocked" : "decode_error");
    }
  }

  recordPosition() {
    const {audio, entry} = this.active;
    if (entry.playback_seq !== null && Number.isFinite(audio.currentTime)) {
      entry.position_seconds = audio.currentTime;
    }
    return entry.position_seconds;
  }

  finish(status) {
    const {audio, entry, controller, blobURL} = this.active;
    this.recordPosition();
    entry.status = status;
    this.active = null;
    controller.abort();
    audio.pause();
    audio.removeAttribute("src");
    audio.load();
    if (blobURL !== null) URL.revokeObjectURL(blobURL);
  }

  stop() {
    if (!this.active) return;
    const started = this.active.entry.playback_seq !== null;
    this.active.entry.failure_reason = started ? null : "cancelled";
    this.finish(started ? "interrupted" : "cancelled");
  }

  snapshot() {
    if (this.active) this.recordPosition();
    // Keep the original exporter field as a transport-position alias.
    return this.attempts.map(entry => ({...entry, heard_seconds: entry.position_seconds}));
  }
};
