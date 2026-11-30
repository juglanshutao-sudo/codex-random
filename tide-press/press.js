(() => {
  "use strict";

  const defaults = Object.freeze({
    seed: 42017, preset: "swell", palette: "indigo",
    height: 62, density: 56, sunX: 0.72, sunY: 0.26
  });
  const titles = { swell: "涌潮", shoal: "浅滩", storm: "风暴" };
  const inks = {
    indigo: ["#193e49", "#68958d", "#c75132"],
    moss: ["#304e43", "#899e74", "#c57c2f"],
    umber: ["#603d40", "#af8376", "#a94232"]
  };
  const prefix = "tide-press/plates/v1/";
  const capacity = 24;

  function number(value, fallback, min, max) {
    if (typeof value !== "number" && !(typeof value === "string" && value.trim())) return fallback;
    const n = Number(value);
    return Number.isFinite(n) ? Math.min(max, Math.max(min, n)) : fallback;
  }

  function normalize(value) {
    const data = value && typeof value === "object" ? value : {};
    return {
      seed: Math.round(number(data.seed, defaults.seed, 1, 999999)),
      preset: typeof data.preset === "string" && Object.hasOwn(titles, data.preset) ? data.preset : defaults.preset,
      palette: typeof data.palette === "string" && Object.hasOwn(inks, data.palette) ? data.palette : defaults.palette,
      height: Math.round(number(data.height, defaults.height, 0, 100)),
      density: Math.round(number(data.density, defaults.density, 0, 100)),
      sunX: number(data.sunX, defaults.sunX, 0.08, 0.92),
      sunY: number(data.sunY, defaults.sunY, 0.12, 0.72)
    };
  }

  function randomSeed() {
    const bits = globalThis.crypto?.getRandomValues
      ? globalThis.crypto.getRandomValues(new Uint32Array(1))[0] / 0x100000000
      : Math.random();
    return 1 + Math.floor(bits * 999999);
  }

  function readRecords(storage) {
    const records = [];
    for (let i = 0; i < storage.length; i++) {
      const key = storage.key(i);
      if (!key?.startsWith(prefix)) continue;
      const raw = storage.getItem(key);
      if (!raw) continue;
      let entry;
      try { entry = JSON.parse(raw); } catch { continue; }
      if (!entry?.state || !Number.isFinite(number(entry.state.seed, NaN, 1, 999999))) continue;
      const timestamp = Date.parse(entry.createdAt);
      records.push({
        id: key.slice(prefix.length), state: normalize(entry.state),
        createdAt: new Date(Number.isFinite(timestamp) ? timestamp : 0).toISOString()
      });
    }
    return records.sort((a, b) => b.createdAt.localeCompare(a.createdAt) || a.id.localeCompare(b.id));
  }

  function load() {
    try { return readRecords(globalThis.localStorage); } catch { return []; }
  }

  const storageError = "浏览器无法保存本地印版。可以先导出 PNG，或复制版式码。";
  const fullError = "已收藏 24 张印版。请先移除一张，再保存新作品。";
  const idFor = state => Object.values(state).join("~");

  function save(value) {
    const state = normalize(value);
    const id = idFor(state);
    let storage, records;
    try {
      storage = globalThis.localStorage;
      records = readRecords(storage);
    } catch { throw new Error(storageError); }
    const duplicate = records.find(item => idFor(item.state) === id);
    if (duplicate) return duplicate;
    if (records.length >= capacity) throw new Error(fullError);

    // One key per recipe keeps saves in separate tabs from overwriting each other's plates.
    const entry = { id, state, createdAt: new Date().toISOString() };
    try {
      storage.setItem(prefix + id, JSON.stringify(entry));
      if (readRecords(storage).length <= capacity) return entry;
      storage.removeItem(prefix + id);
    } catch { throw new Error(storageError); }
    throw new Error(fullError);
  }

  function remove(id) {
    if (typeof id !== "string" || !id) return;
    try { globalThis.localStorage.removeItem(prefix + id); }
    catch { throw new Error("浏览器未能移除这张印版，请重试。"); }
  }

  function shareURL(value) {
    const url = new URL(globalThis.location.href);
    url.hash = new URLSearchParams({ tide: "1", ...normalize(value) }).toString();
    return url.href;
  }

  function stateFromHash(hash = globalThis.location.hash) {
    const params = new URLSearchParams(String(hash).replace(/^#/, ""));
    if (params.get("tide") !== "1" || !Number.isFinite(number(params.get("seed"), NaN, 1, 999999))) return null;
    return normalize(Object.fromEntries(params));
  }

  function drawProof(canvas, value) {
    const state = normalize(value);
    const width = canvas.width;
    const scale = width / 3000;
    const margin = 120;
    const imageWidth = 3000 - 2 * margin;
    const imageHeight = Math.round(imageWidth / 1.68);
    const imageTop = 115;
    const imageBottom = imageTop + imageHeight;
    canvas.height = Math.round((imageBottom + 230) * scale);

    const artwork = document.createElement("canvas");
    artwork.width = Math.max(1, Math.round(imageWidth * scale));
    artwork.height = Math.max(1, Math.round(imageHeight * scale));
    globalThis.TideArt.draw(artwork.getContext("2d"), artwork.width, artwork.height, state);

    const ctx = canvas.getContext("2d");
    const [deep, middle, accent] = inks[state.palette];
    ctx.save();
    ctx.scale(scale, scale);
    ctx.fillStyle = "#f4f0e4";
    ctx.fillRect(0, 0, 3000, canvas.height / scale);
    ctx.fillStyle = deep;
    ctx.textBaseline = "middle";
    ctx.font = "bold 32px Arial, sans-serif";
    ctx.fillText("TIDE PRESS", margin, 67);
    ctx.textAlign = "right";
    ctx.font = "25px 'Courier New', monospace";
    ctx.fillText("WOODCUT STUDIES", 3000 - margin, 67);
    ctx.drawImage(artwork, margin, imageTop, imageWidth, imageHeight);
    ctx.textAlign = "left";
    ctx.font = "bold 78px 'Noto Serif CJK SC', 'Songti SC', SimSun, serif";
    ctx.fillText(titles[state.preset], margin, imageBottom + 99);
    ctx.font = "italic 49px Georgia, serif";
    ctx.fillText({ swell: "Swell", shoal: "Shoal", storm: "Storm" }[state.preset], margin + 212, imageBottom + 104);
    ctx.font = "28px 'Courier New', monospace";
    ctx.fillText(`PLATE Nº ${String(state.seed).padStart(6, "0")}`, margin + 2, imageBottom + 169);
    ctx.textAlign = "right";
    ctx.fillText(state.palette.toUpperCase(), 3000 - margin, imageBottom + 169);
    [deep, middle, accent].forEach((color, i) => {
      ctx.fillStyle = color;
      ctx.fillRect(3000 - margin - 143 + i * 49, imageBottom + 82, 45, 26);
    });
    ctx.restore();
    return canvas;
  }

  // Canvas encoders usually mark a PNG as 96 dpi. The physical size of this
  // edition is 10 inches wide, so write an explicit 300 dpi pHYs chunk.
  async function printResolution(blob) {
    const bytes = new Uint8Array(await blob.arrayBuffer());
    const view = new DataView(bytes.buffer);
    const chunk = new Uint8Array(21);
    const header = new DataView(chunk.buffer);
    header.setUint32(0, 9);
    chunk.set([112, 72, 89, 115], 4);
    header.setUint32(8, 11811);
    header.setUint32(12, 11811);
    chunk[16] = 1;
    let crc = 0xffffffff;
    for (const byte of chunk.subarray(4, 17)) {
      crc ^= byte;
      for (let bit = 0; bit < 8; bit++) crc = (crc >>> 1) ^ (0xedb88320 & -(crc & 1));
    }
    header.setUint32(17, ~crc);

    let position = 8;
    while (position + 12 <= bytes.length) {
      const length = view.getUint32(position);
      const type = String.fromCharCode(...bytes.subarray(position + 4, position + 8));
      if (type === "pHYs" || type === "IDAT") {
        const after = position + (type === "pHYs" ? length + 12 : 0);
        return new Blob([bytes.subarray(0, position), chunk, bytes.subarray(after)], { type: "image/png" });
      }
      position += length + 12;
    }
    throw new Error("PNG 编码失败，请重新拓印。");
  }

  async function exportPNG(value) {
    const state = normalize(value);
    const canvas = document.createElement("canvas");
    canvas.width = 3000;
    drawProof(canvas, state);
    const raw = await new Promise(resolve => canvas.toBlob(resolve, "image/png"));
    if (!raw) throw new Error("浏览器未能生成 PNG，请重新拓印。");
    const blob = await printResolution(raw);
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    const filename = `tide-press-${state.preset}-${String(state.seed).padStart(6, "0")}.png`;
    link.download = filename;
    link.href = url;
    document.body.append(link);
    try { link.click(); }
    finally {
      link.remove();
      setTimeout(() => URL.revokeObjectURL(url), 30000);
    }
    return { filename, width: canvas.width, height: canvas.height };
  }

  globalThis.TidePress = Object.freeze({
    defaults, normalize, randomSeed, load, save, remove, exportPNG, drawProof, stateFromHash, shareURL
  });
})();
