import {BEAT, render} from './engine.mjs';

// Read slightly behind the pointer so that both ends of an incoming segment
// are known. Playback and file export use the same interpolating renderer.
class NeedleMonitor extends AudioWorkletProcessor {
  constructor() {
    super();
    this.port.onmessage = ({data}) => {
      if (data.sample) this.sample = data.sample;
      if ('score' in data) this.score = data.score;
      if ('origin' in data) this.origin = data.origin;
    };
  }
  process(inputs, outputs) {
    const out = outputs[0][0];
    if (this.score && this.sample) {
      const first = Math.round((currentTime - this.origin - .065) * sampleRate);
      const lo = Math.max(0, -first), end = Math.min(out.length, Math.ceil(8 * BEAT * sampleRate) - first);
      if (lo < end) out.set(render(this.score, this.sample, first+lo, end-lo, sampleRate), lo);
    }
    return true;
  }
}
registerProcessor('needle-monitor', NeedleMonitor);
