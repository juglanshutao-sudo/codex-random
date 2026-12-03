// Geometry is shared by the offline editor, print renderer and tests.
function makeMarblingEngine() {
  function compile(ops) {
    return ops.map(op => {
      if (op.kind === 'drop') return {...op, rr: op.r * op.r};
      const a = op.angle * Math.PI / 180;
      return {...op, c: Math.cos(a), s: Math.sin(a)};
    });
  }
  function shear(x, y, op) {
    const normal = (-op.s * x + op.c * y - op.offset) / op.pitch;
    const z = (normal - Math.round(normal)) * 2;
    // A rational ridge, zero at the midline, with matching slopes at ±1.
    const shoulder = 1 - z * z;
    return op.travel * shoulder * shoulder / (1 + 10 * z * z);
  }
  function undoComb(x, y, op) {
    const d = shear(x, y, op);
    return [x - op.c * d, y - op.s * d];
  }
  function pigment(x, y, ops, base) {
    for (let i = ops.length - 1; i >= 0; --i) {
      const op = ops[i];
      if (op.kind === 'comb') {
        const d = shear(x, y, op);
        x -= op.c * d;
        y -= op.s * d;
      } else if (op.rr > 0) {
        const dx = x - op.x, dy = y - op.y, distance = dx * dx + dy * dy;
        if (distance <= op.rr) return op.ink;
        const k = Math.sqrt(1 - op.rr / distance);
        x = op.x + dx * k;
        y = op.y + dy * k;
      }
    }
    return base;
  }
  function raster({sheet, width, height, count, samples = 1, bleedPixels = 0}) {
    const ops = compile(sheet.ops.slice(0, count));
    const palette = sheet.palette.map(hex => [1,3,5].map(i => parseInt(hex.slice(i,i+2),16)));
    const bytes = new Uint8ClampedArray(width * height * 4);
    const n = samples * samples, scaleX = 200 / (width - 2 * bleedPixels), scaleY = 120 / (height - 2 * bleedPixels);
    let offset = 0;
    for (let j = 0; j < height; ++j) {
      for (let i = 0; i < width; ++i) {
        let red = 0, green = 0, blue = 0;
        for (let sy = 0; sy < samples; ++sy) {
          for (let sx = 0; sx < samples; ++sx) {
            const ink = pigment((i - bleedPixels + (sx+.5)/samples) * scaleX, (j - bleedPixels + (sy+.5)/samples) * scaleY, ops, sheet.base);
            const rgb = palette[ink];
            red += rgb[0]; green += rgb[1]; blue += rgb[2];
          }
        }
        bytes[offset++] = red/n; bytes[offset++] = green/n; bytes[offset++] = blue/n; bytes[offset++] = 255;
      }
    }
    return bytes;
  }
  return {compile, shear, undoComb, pigment, raster};
}
if (typeof module !== 'undefined') module.exports = makeMarblingEngine();
