/* A silent indexed-colour GIF89a workprint. One complete image per exposure. */
'use strict';
const Workprint = (() => {
  const light = [246, 220, 171], ink = [44, 28, 43];
  const delta = ink.map((value, k) => value - light[k]);
  const lengthSquared = delta.reduce((sum, value) => sum + value * value, 0);
  const word = value => [value & 255, value >> 8];
  const palette = [];
  for (let shade = 0; shade < 256; shade++) {
    for (let channel = 0; channel < 3; channel++)
      palette.push(Math.round(light[channel] + delta[channel] * shade / 255));
  }

  function indexed(rgba) {
    const indices = new Uint8Array(rgba.length / 4);
    for (let i = 0; i < indices.length; i++) {
      const offset = i * 4;
      const projected = (rgba[offset] - light[0]) * delta[0] +
        (rgba[offset + 1] - light[1]) * delta[1] + (rgba[offset + 2] - light[2]) * delta[2];
      indices[i] = Math.max(0, Math.min(255, Math.round(projected * 255 / lengthSquared)));
    }
    return indices;
  }

  function compress(indices) {
    // Reset before the 9-to-10-bit boundary; codes 256 and 257 mean clear and EOI.
    const output = [], dictionary = new Map();
    let bits = 0, count = 0, next = 258;
    function put(code) {
      bits |= code << count;
      count += 9;
      while (count >= 8) {
        output.push(bits & 255);
        bits >>>= 8;
        count -= 8;
      }
    }
    put(256);
    let prefix = indices[0];
    for (let i = 1; i < indices.length; i++) {
      const symbol = indices[i], key = (prefix << 8) | symbol;
      const code = dictionary.get(key);
      if (code !== undefined) {
        prefix = code;
        continue;
      }
      put(prefix);
      if (next < 510) dictionary.set(key, next++);
      else {
        put(256);
        dictionary.clear();
        next = 258;
      }
      prefix = symbol;
    }
    put(prefix);
    put(257);
    if (count) output.push(bits & 255);
    return Uint8Array.from(output);
  }

  async function encode(scene, start, end, progress) {
    const {WIDTH: w, HEIGHT: h} = PinFilm;
    const parts = ['GIF89a', Uint8Array.from([...word(w), ...word(h), 0xf7, 0, 0, ...palette])];
    // No repeat extension: an authored short stops at its final frame.
    const total = end - start;
    for (let i = 0; i < total; i++) {
      const {pins, tilt} = PinFilm.sample(scene, start + i);
      const packed = compress(indexed(PinFilm.render(pins, tilt)));
      const delay = Math.round((i + 1) * 100 / scene.fps) - Math.round(i * 100 / scene.fps);
      parts.push(Uint8Array.from([0x21, 0xf9, 4, 4, ...word(delay), 0, 0,
        0x2c, 0, 0, 0, 0, ...word(w), ...word(h), 0, 8]));
      // Sub-blocks contain at most 255 compressed bytes.
      for (let j = 0; j < packed.length; j += 255) {
        const block = packed.subarray(j, j + 255);
        parts.push(Uint8Array.of(block.length), block);
      }
      parts.push(Uint8Array.of(0));
      if ((i + 1) % 8 === 0 || i + 1 === total) {
        progress(i + 1, total);
        await new Promise(resolve => setTimeout(resolve, 0));
      }
    }
    parts.push(Uint8Array.of(0x3b));
    return new Blob(parts, {type: 'image/gif'});
  }
  return {encode};
})();
