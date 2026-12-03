/* The same interleaved PCM is decoded for playback and written to WAV. */
(function (root) {
  const RATE = 24000;
  const FRAMES = RATE / 4;
  const MODES = ['stereo', 'swap', 'left', 'right'];
  const SCALE = [60, 62, 64, 65, 67, 69, 71, 72];
  const defaultBeats = () => SCALE.map((a, i) => ({a, b: SCALE[7-i], reverse: Boolean(i % 2)}));
  function checkBeats(beats) {
    if (!Array.isArray(beats) || beats.length !== 8) throw Error('需要八拍谱面');
    return beats.map(beat => {
      if (!beat || ![beat.a, beat.b].every(n => Number.isInteger(n) && n >= 48 && n <= 84)
          || typeof beat.reverse !== 'boolean') throw Error('音符或耳别无效');
      return {a: beat.a, b: beat.b, reverse: beat.reverse};
    });
  }
  function channels(beat, mode) {
    const reversed = beat.reverse !== (mode === 'swap');
    const pair = reversed ? [beat.b, beat.a] : [beat.a, beat.b];
    if (mode === 'right') pair[0] = null;
    if (mode === 'left') pair[1] = null;
    return pair;
  }
  const hz = n => 440 * 2 ** ((n - 69) / 12);
  function note(n) {
    return n === null ? '—' : ['C','C♯','D','D♯','E','F','F♯','G','G♯','A','A♯','B'][n % 12] + (Math.floor(n / 12) - 1);
  }
  function render(beats, mode) {
    if (!MODES.includes(mode)) throw Error('听法无效');
    const pcm = new Int16Array(8 * FRAMES * 2);
    checkBeats(beats).forEach((beat, i) => channels(beat, mode).forEach((key, side) => {
      if (key === null) return;
      const omega = 2 * Math.PI * hz(key) / RATE;
      for (let j = 0; j < FRAMES; j++) {
        const gain = Math.sin(Math.PI / 2 * Math.min(1, j / 120, (FRAMES - 1 - j) / 120)) ** 2;
        pcm[2 * (i * FRAMES + j) + side] = Math.round(6500 * gain * Math.sin(omega * j));
      }
    }));
    return pcm;
  }
  function wav(pcm) {
    const data = new ArrayBuffer(44 + pcm.length * 2);
    const view = new DataView(data);
    const tag = (offset, s) => [...s].forEach((c, i) => view.setUint8(offset+i, c.charCodeAt(0)));
    tag(0,'RIFF'); view.setUint32(4, data.byteLength - 8, true); tag(8,'WAVE'); tag(12,'fmt ');
    view.setUint32(16,16,true); view.setUint16(20,1,true); view.setUint16(22,2,true);
    view.setUint32(24,RATE,true); view.setUint32(28,RATE*4,true); view.setUint16(32,4,true);
    view.setUint16(34,16,true); tag(36,'data'); view.setUint32(40,pcm.length*2,true);
    pcm.forEach((v,i) => view.setInt16(44+2*i,v,true));
    return data;
  }
  const api = {RATE, FRAMES, MODES, defaultBeats, checkBeats, channels, hz, note, render, wav};
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.EarLoom = api;
})(globalThis);
