// Classic script also works when index.html is opened from disk.
const Ripple = (() => {
  const TAU = 2 * Math.PI;
  const WIDTH = 150;
  const HEIGHT = 100;
  const palettes = {
    tide: { name: 'Indigo / persimmon', paper: [249, 234, 205], crest: [34, 49, 77], trough: [206, 74, 44] },
    moss: { name: 'Pine / ochre', paper: [244, 233, 197], crest: [31, 65, 53], trough: [177, 108, 40] },
    night: { name: 'Chalk / lilac', paper: [44, 41, 56], crest: [229, 217, 186], trough: [176, 147, 196] }
  };
  const source = (x, y, phase) => ({ x, y, phase });
  const study = (name, wavelength, angle, ink, sources) =>
    ({ version: 1, name, wavelength, angle, ink, sources });
  const studies = [
    study('Tidal fold', 18, 42, 'tide', [source(52, 57, 0), source(98, 40, 65)]),
    study('Counterpoint', 23, 12, 'moss', [source(47, 54, 0), source(103, 54, 180)]),
    study('Night choir', 25, 188, 'night', [source(48, 62, 0), source(68, 33, 110), source(111, 52, 230)])
  ];
  function finite(value, lo, hi) {
    return Number.isFinite(value) && value >= lo && value <= hi;
  }
  function validate(data) {
    if (!data || data.version !== 1 || typeof data.name !== 'string' || !data.name.trim() ||
        data.name.length > 64 || typeof data.ink !== 'string' || !Object.hasOwn(palettes, data.ink) ||
        !finite(data.wavelength, 8, 40) || !finite(data.angle, 0, 360) ||
        !Array.isArray(data.sources) || data.sources.length < 1 || data.sources.length > 5 ||
        !data.sources.every(s => s && finite(s.x, 0, WIDTH) && finite(s.y, 0, HEIGHT) && finite(s.phase, 0, 360))) {
      throw Error('Recipe must be a version 1 plate with 1–5 sources and valid settings.');
    }
    return study(data.name.trim(), data.wavelength, data.angle, data.ink, data.sources.map(s => source(s.x, s.y, s.phase)));
  }
  // Expansion of cos(kr + phase - time). Cache spatial coefficients so only
  // a dot product and ink lookup are required per pixel on subsequent frames.
  function coefficients(recipe, x, y) {
    let real = 0, imag = 0;
    const k = TAU / recipe.wavelength;
    for (const s of recipe.sources) {
      const a = k * Math.hypot(x - s.x, y - s.y) + s.phase * TAU / 360;
      real += Math.cos(a);
      imag += Math.sin(a);
    }
    return [real / recipe.sources.length, imag / recipe.sources.length];
  }
  function field(recipe, w, h) {
    const real = new Float32Array(w*h), imag = new Float32Array(w*h);
    for (let j = 0; j < h; j++) {
      for (let i = 0; i < w; i++) {
        const idx = j * w + i;
        [real[idx], imag[idx]] = coefficients(recipe, (i + 0.5) * WIDTH / w, (j + 0.5) * HEIGHT / h);
      }
    }
    return {real, imag};
  }
  // Map elevation into a broad ink area with narrower engraved lines on its
  // shoulders. The zero-displacement region keeps the paper colour.
  function inkCoverage(z) {
    if (z > .59) return 1;
    const distance = Math.min(Math.abs(z - .16) - .019, Math.abs(z - .29) - .023, Math.abs(z - .43) - .038);
    return Math.min(1, Math.max(0, .5 - distance / .014));
  }
  function inkTable(palette, film = 'composite') {
    const n = 2048, table = new Uint8ClampedArray((2*n + 1)*4);
    for (let i = -n; i <= n; i++) {
      const z = i / n, coverage = inkCoverage(Math.abs(z)), pos = (i + n)*4;
      if (film === 'composite') {
        const ink = z >= 0 ? palette.crest : palette.trough;
        for (let c=0; c<3; c++) table[pos+c] = palette.paper[c] + (ink[c] - palette.paper[c])*coverage;
      } else {
        const hasInk = film === (z >= 0 ? 'crest' : 'trough');
        table.fill(hasInk ? 255 * (1-coverage) : 255, pos, pos+3);
      }
      table[pos+3] = 255;
    }
    return new Uint32Array(table.buffer);
  }
  function paint(f, angle, lookup, rgba) {
    const time = angle * TAU / 360, c = Math.cos(time), s = Math.sin(time);
    const view = new Uint32Array(rgba.buffer, rgba.byteOffset, rgba.byteLength/4);
    for (let i = 0; i < view.length; i++) {
      const z = f.real[i]*c + f.imag[i]*s;
      view[i] = lookup[2048 + Math.round(2048*z)];
    }
  }
  return { WIDTH, HEIGHT, palettes, studies, validate, coefficients, field, inkTable, paint };
})();
if (typeof module !== 'undefined') module.exports = Ripple;
