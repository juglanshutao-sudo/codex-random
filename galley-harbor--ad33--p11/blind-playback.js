// Positions and playing events describe the browser transport. They do not measure human hearing.
window.BlindPlayback = class BlindPlayback {
  constructor({onState, onProgress, onComplete}) {
    this.onState = onState;
    this.onProgress = onProgress;
    this.onComplete = onComplete;
    this.attempts = [];
    this.playbackCount = 0;
    this.active = null;
  }

  play({cue, track, source, after_reveal, after_any_reveal}, durationSeconds) {
    this.stop();
    const audio = new Audio();
    const entry = {
      seq: this.attempts.length + 1,
      playback_seq: null,
      cue, track, source, after_reveal, after_any_reveal,
      duration_seconds: durationSeconds,
      position_seconds: 0,
      status: "loading"
    };
    this.attempts.push(entry);
    this.active = {audio, entry};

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
    const failed = () => {
      if (!isCurrent()) return;
      this.finish("failed");
      this.onState("failed", track);
    };
    audio.addEventListener("error", failed);
    this.onProgress(0);
    this.onState("loading", track);
    audio.src = source;
    audio.play().catch(failed);
  }

  recordPosition() {
    const {audio, entry} = this.active;
    if (entry.playback_seq !== null && Number.isFinite(audio.currentTime)) {
      entry.position_seconds = audio.currentTime;
    }
    return entry.position_seconds;
  }

  finish(status) {
    const {audio, entry} = this.active;
    this.recordPosition();
    entry.status = status;
    this.active = null;
    audio.pause();
    audio.removeAttribute("src");
    audio.load();
  }

  stop() {
    if (!this.active) return;
    const started = this.active.entry.playback_seq !== null;
    this.finish(started ? "interrupted" : "cancelled");
  }

  snapshot() {
    if (this.active) this.recordPosition();
    // Keep the original exporter field as a transport-position alias.
    return this.attempts.map(entry => ({...entry, heard_seconds: entry.position_seconds}));
  }
};
