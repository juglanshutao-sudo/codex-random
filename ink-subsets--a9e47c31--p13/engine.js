/* RGB filter model with Oklab nearest-neighbour assignment. */
(function (root) {
  "use strict";
  const fromHex = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16));
  const linear = x => (x /= 255) <= 0.04045 ? x / 12.92 : ((x + 0.055) / 1.055) ** 2.4;
  const srgb = x => Math.round(255 * (x <= 0.0031308 ? 12.92 * x : 1.055 * x ** (1 / 2.4) - 0.055));
  const lut = Array.from({length:256}, (_, i) => linear(i));
  function lab(rgb) {
    const [r, g, b] = rgb.map(x => lut[x]);
    const l = Math.cbrt(.4122214708*r+.5363325363*g+.0514459929*b);
    const m = Math.cbrt(.2119034982*r+.6806995451*g+.1073969566*b);
    const s = Math.cbrt(.0883024619*r+.2817188376*g+.6299787005*b);
    return [.2104542553*l+.793617785*m-.0040720468*s, 1.9779984951*l-2.428592205*m+.4505937099*s, .0259040371*l+.7827717662*m-.808675766*s];
  }
  function palette(paper, inks) {
    const sheet = fromHex(paper).map(linear);
    const filters = inks.map(i => fromHex(i.color).map(linear));
    return Array.from({length:1 << inks.length}, (_, bits) => {
      const rgb = sheet.map((val, c) => srgb(filters.reduce((v, f, i) => bits & (1 << i) ? v * f[c] : v, val)));
      return {bits, rgb, lab:lab(rgb), count:bits.toString(2).replace(/0/g,"").length};
    });
  }
  function nearest(rgb, colors) {
    const p = lab(rgb);
    let best = colors[0], dist = Infinity;
    for (const c of colors) {
      const d = (p[0]-c.lab[0])**2+(p[1]-c.lab[1])**2+(p[2]-c.lab[2])**2;
      if (d < dist || (d === dist && c.count < best.count)) { best = c; dist = d; }
    }
    return best.bits;
  }
  function separate(data, colors) {
    const ids = new Uint8Array(data.length / 4), freq = new Uint32Array(colors.length);
    const cache = new Map();
    for (let i=0; i<ids.length; i++) {
      const j = i*4, alpha = data[j+3]/255;
      const rgb = [0,1,2].map(c => Math.round(data[j+c]*alpha+colors[0].rgb[c]*(1-alpha)));
      const key = rgb[0]*65536+rgb[1]*256+rgb[2];
      let id = cache.get(key);
      if (id === undefined) { id = nearest(rgb, colors); cache.set(key, id); }
      ids[i] = id; freq[id]++;
    }
    return {ids, freq};
  }
  function shifted(ids, w, h, shifts) {
    const result = new Uint8Array(ids.length);
    for (let n=0; n<shifts.length; n++) {
      const [dx,dy] = shifts[n], bit = 1 << n;
      for (let y=Math.max(0,-dy); y<Math.min(h,h-dy); y++) {
        for (let x=Math.max(0,-dx); x<Math.min(w,w-dx); x++)
          result[(y+dy)*w+x+dx] |= ids[y*w+x] & bit;
      }
    }
    return result;
  }
  const api = {fromHex, palette, nearest, separate, shifted};
  if (typeof module !== "undefined") module.exports = api;
  else root.Ink = api;
})(globalThis);
