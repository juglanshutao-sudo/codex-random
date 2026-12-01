(() => {
  "use strict";
  const sampleRate = 48000;
  const speed = 0.25;
  const pause = 0.18;
  let context;
  let current;

  function stop() {
    const session = current;
    current = null;
    if (!session) return;
    for (const source of session.sources) {
      source.onended = null;
      source.stop();
      source.disconnect();
    }
    session.gain?.disconnect();
  }

  async function play(samples, onFinish) {
    stop();
    if (!samples?.length) throw new RangeError("没有可播放的读数");
    const session = {sources: [], gain: null};
    current = session;

    try {
      if (!context || context.state === "closed") {
        const AudioContext = globalThis.AudioContext || globalThis.webkitAudioContext;
        if (!AudioContext) throw new Error("浏览器不支持音频播放");
        context = new AudioContext();
      }
      // Resume directly in the gesture handler. A station change can cancel the
      // pending request before the browser returns its audio device.
      if (context.state !== "running") await context.resume();
      if (current !== session) return;

      const buffer = context.createBuffer(1, samples.length, sampleRate);
      buffer.copyToChannel(samples, 0);
      let peak = 0;
      for (const value of samples) peak = Math.max(peak, Math.abs(value));
      session.gain = context.createGain();
      session.gain.gain.value = peak > 0.75 ? 0.75 / peak : 1;
      session.gain.connect(context.destination);

      const firstStart = context.currentTime + 0.015;
      const spacing = buffer.duration / speed + pause;
      for (let repeat = 0; repeat < 3; repeat++) {
        const source = context.createBufferSource();
        source.buffer = buffer;
        source.playbackRate.value = speed;
        source.connect(session.gain);
        if (repeat === 2) {
          source.onended = () => {
            if (current !== session) return;
            current = null;
            for (const node of session.sources) node.disconnect();
            session.gain.disconnect();
            onFinish?.();
          };
        }
        source.start(firstStart + repeat * spacing);
        session.sources.push(source);
      }
    } catch (error) {
      if (current !== session) return;
      stop();
      throw error;
    }
  }

  globalThis.SurveyPlayer = {play, stop};
})();
