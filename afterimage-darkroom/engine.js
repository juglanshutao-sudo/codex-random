(function () {
  "use strict";

  function clamp(value, minimum, maximum) {
    return Math.max(minimum, Math.min(maximum, value));
  }

  function createOutput({ width, height }) {
    if (typeof ImageData !== "undefined") return new ImageData(width, height);
    return { width, height, data: new Uint8ClampedArray(width * height * 4) };
  }

  function luminance(pixels, i) {
    return Math.round(0.2126 * pixels[i] + 0.7152 * pixels[i + 1] + 0.0722 * pixels[i + 2]);
  }

  function paperColors(tone) {
    const tint = tone === "warm" ? [11, 2, -14] : tone === "cool" ? [-9, 1, 12] : [0, 0, 0];
    const colors = new Uint8ClampedArray(256 * 3);
    for (let level = 0; level < 256; level++) {
      // Color belongs to the silver midtones. Both ends of the scale stay neutral.
      const t = level / 255;
      const amount = 4 * t * (1 - t);
      colors[level * 3] = level + tint[0] * amount;
      colors[level * 3 + 1] = level + tint[1] * amount;
      colors[level * 3 + 2] = level + tint[2] * amount;
    }
    return colors;
  }

  function renderPrint(source, settings, offsets, mask) {
    const { data, width, height } = source;
    const output = createOutput(source);
    const target = output.data;
    const exposure = clamp(settings.exposure ?? 0, -2, 2);
    const contrast = 2 ** ((clamp(settings.grade ?? 2, 0, 5) - 2) / 4);
    const colors = paperColors(settings.tone);
    const density = new Float64Array(256);

    // A sigmoid response in log exposure preserves a shoulder and toe. Grade
    // changes its slope; an additional stop doubles the light reaching the paper.
    density[0] = Infinity;
    for (let level = 1; level < 255; level++) {
      density[level] = ((255 - level) / level) ** contrast;
    }

    for (let band = 0; band < offsets.length; band++) {
      const light = 2 ** (exposure + offsets[band]);
      const levels = new Uint8ClampedArray(256);
      for (let level = 0; level < 256; level++) {
        levels[level] = Math.round(255 / (1 + density[level] * light));
      }
      const left = Math.ceil(band * width / offsets.length);
      const right = Math.ceil((band + 1) * width / offsets.length);
      for (let row = 0; row < height; row++) {
        const end = row * width + right;
        for (let pixel = row * width + left; pixel < end; pixel++) {
          const i = pixel * 4;
          const gray = luminance(data, i);
          let level = levels[gray];
          if (mask && mask[pixel] && gray > 0 && gray < 255) {
            const localLight = light * 2 ** mask[pixel];
            level = Math.round(255 / (1 + density[gray] * localLight));
          }
          const color = level * 3;
          target[i] = colors[color];
          target[i + 1] = colors[color + 1];
          target[i + 2] = colors[color + 2];
          target[i + 3] = data[i + 3];
        }
      }
    }
    return output;
  }

  function processPixels(imageData, settings = {}, mask = null, mode = "print") {
    if (mode !== "negative") return renderPrint(imageData, settings, [0], mask);
    const output = createOutput(imageData);
    const { data } = imageData;
    for (let i = 0; i < data.length; i += 4) {
      const value = 255 - luminance(data, i);
      output.data[i] = output.data[i + 1] = output.data[i + 2] = value;
      output.data[i + 3] = data[i + 3];
    }
    return output;
  }

  function paintMask(mask, width, height, x, y, radius, strength) {
    const reach = radius * Math.min(width, height);
    if (reach <= 0 || !strength) return mask;
    // Pixel centers sit half a pixel inside the image bounds.
    const cx = x * width - 0.5;
    const cy = y * height - 0.5;
    const left = Math.max(0, Math.ceil(cx - reach));
    const right = Math.min(width - 1, Math.floor(cx + reach));
    const top = Math.max(0, Math.ceil(cy - reach));
    const bottom = Math.min(height - 1, Math.floor(cy + reach));
    for (let py = top; py <= bottom; py++) {
      for (let px = left; px <= right; px++) {
        const distance = Math.hypot(px - cx, py - cy) / reach;
        if (distance >= 1) continue;
        const feather = 1 - distance * distance * (3 - 2 * distance);
        mask[py * width + px] += strength * feather;
      }
    }
    return mask;
  }

  function renderStrip(imageData, settings = {}, offsets = [-1, -0.5, 0, 0.5, 1], mask = null) {
    return renderPrint(imageData, settings, offsets.length ? offsets : [0], mask);
  }

  const engine = { processPixels, paintMask, renderStrip };
  if (typeof window !== "undefined") window.DarkroomEngine = engine;
  if (typeof module !== "undefined" && module.exports) module.exports = engine;
})();
