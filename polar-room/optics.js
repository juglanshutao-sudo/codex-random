// Ideal linear polarizers and lossless retarders at normal incidence.
// Input is unit intensity after a fixed horizontal polarizer. Optical path
// differences are wavelength-independent. Coarse 20 nm spectral integration,
// a D65 source and sRGB gamut clipping approximate the camera/display color.
(function () {
  'use strict';

  const doubleAngle = Math.PI / 90;
  const fullTurn = 2 * Math.PI;

  // Data adapted from International Commission on Illumination (CIE), 2019.
  // https://doi.org/10.25039/CIE.DS.xvudnb9b · https://doi.org/10.25039/CIE.DS.hjfjmt59
  // The following rounded, 20 nm subset is licensed under CC BY-SA 4.0.
  // https://creativecommons.org/licenses/by-sa/4.0/
  // Wavelength (nm), CIE 1931 2° x̄, ȳ, z̄, and relative D65 power.
  const samples = [
    [400, .01431, .000396, .06785, 82.75], [420, .13438, .004, .6456, 93.43],
    [440, .34828, .023, 1.74706, 104.87], [460, .2908, .06, 1.6692, 117.81],
    [480, .09564, .13902, .81295, 115.92], [500, .0049, .323, .272, 109.35],
    [520, .06327, .71, .07825, 104.79], [540, .2904, .954, .0203, 104.41],
    [560, .5945, .995, .0039, 100], [580, .9163, .87, .00165, 95.79],
    [600, 1.0622, .631, .0008, 90.01], [620, .85445, .381, .00019, 87.70],
    [640, .4479, .175, .00002, 83.70], [660, .1649, .061, 0, 80.21],
    [680, .04677, .017, 0, 78.28], [700, .01136, .0041, 0, 71.61]
  ];
  const bands = samples.map(([wavelength, x, y, z, power]) => ({
    wavelength,
    r: power * (3.2406 * x - 1.5372 * y - .4986 * z),
    g: power * (-.9689 * x + 1.8758 * y + .0415 * z),
    b: power * (.0557 * x - .2040 * y + 1.057 * z)
  }));
  // Normalize each sensor channel to the sampled white reference.
  for (const channel of ['r', 'g', 'b']) {
    const white = bands.reduce((sum, band) => sum + band[channel], 0);
    for (const band of bands) band[channel] /= white;
  }

  function prepare(layers) {
    return layers.map(({axis, opd}) => ({
      x: Math.cos(axis * doubleAngle), y: Math.sin(axis * doubleAngle), opd
    }));
  }

  function intensity(layers, analyzerX, analyzerY, wavelength) {
    // The normalized Stokes vector rotates by each layer's phase lag about
    // that retarder axis on the Poincaré sphere (equivalent to Jones calculus).
    let q = 1, u = 0, v = 0;
    for (const {x, y, opd} of layers) {
      const phase = fullTurn * opd / wavelength;
      const cos = Math.cos(phase), sin = Math.sin(phase);
      const along = x * q + y * u;
      const across = x * u - y * q;
      const rotated = cos * across - sin * v;
      v = sin * across + cos * v;
      q = x * along - y * rotated;
      u = y * along + x * rotated;
    }
    return Math.min(1, Math.max(0, (1 + q * analyzerX + u * analyzerY) / 2));
  }

  function transmission(layers, analyzerDeg, wavelengthNm) {
    const angle = doubleAngle * analyzerDeg;
    return intensity(prepare(layers), Math.cos(angle), Math.sin(angle), wavelengthNm);
  }

  function srgb(value) {
    const linear = Math.max(0, Math.min(1, value));
    const encoded = linear <= .0031308 ? linear * 12.92 : 1.055 * linear ** (1 / 2.4) - .055;
    return Math.round(255 * encoded);
  }

  function color(layers, analyzerDeg) {
    const angle = doubleAngle * analyzerDeg;
    const x = Math.cos(angle), y = Math.sin(angle);
    const stack = prepare(layers);
    let r = 0, g = 0, b = 0;
    for (const band of bands) {
      const light = intensity(stack, x, y, band.wavelength);
      r += light * band.r;
      g += light * band.g;
      b += light * band.b;
    }
    return [srgb(r), srgb(g), srgb(b)];
  }

  const api = { transmission, color };
  if (typeof module === 'object' && module.exports) module.exports = api;
  else globalThis.PolarOptics = api;
})();
