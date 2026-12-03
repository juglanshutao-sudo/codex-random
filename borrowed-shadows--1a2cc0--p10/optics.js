"use strict";
const Optics = (() => {
  const width = 880, height = 430;
  const ambient = [0.012, 0.008, 0.018];
  const lights = [[0.73, 0.063, 0.045], [0.096, 0.61, 0.092], [0.043, 0.092, 0.61]];
  const limit = (x, low, high) => Math.max(low, Math.min(high, x));
  function projection(light, object, depth, screen = 100) {
    return light + (object - light) * screen / depth;
  }
  // Points in the art file are neutral-lamp screen coordinates.
  function offset(lightDelta, objectOffset, depth) {
    return projection(lightDelta, objectOffset, depth);
  }
  function srgb(linear) {
    return Math.round(255 * (linear <= .0031308 ? 12.92 * linear : 1.055 * linear ** (1 / 2.4) - .055));
  }
  function color(visibility) {
    return ambient.map((a, channel) => srgb(limit(lights.reduce(
      (sum, lamp, i) => sum + lamp[channel] * visibility[i], a), 0, 1)));
  }
  const palette = Array.from({length:8}, (_, mask) =>
    color([1, 2, 4].map(bit => Number(!(mask & bit)))));
  return {width, height, color, palette, offset, projection, limit};
})();
if (typeof module !== "undefined") module.exports = Optics;
