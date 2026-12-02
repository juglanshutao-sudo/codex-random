export const LENGTH = 124;
export const SCALE = 8;
export const WIDTH = LENGTH * SCALE;
export const BLEED = 6;
export const COUNTS = [8, 12, 24, 36, 48, 64, 96];
export const PITCHES = [0.5, 0.75, 1, 1.25, 1.5, 2, 2.5];
export const SIDES = ["front", "back"];

export function canvas(w, h) {
  const result = document.createElement("canvas");
  result.width = w;
  result.height = h;
  return result;
}

export async function loadImage(url) {
  const image = new Image();
  image.src = url;
  await image.decode();
  return image;
}

export function target(image, n, pitch, fit = "cover") {
  const c = canvas(WIDTH, n * pitch * SCALE);
  const scale = Math.max(c.width / image.width, c.height / image.height);

  const ctx = c.getContext("2d");
  ctx.fillStyle = "white";
  ctx.fillRect(0, 0, c.width, c.height);
  if (fit === "contain") {
    const factor = Math.min(c.width / image.width, c.height / image.height);
    const w = Math.max(1, Math.round(image.width * factor)), h = Math.max(1, Math.round(image.height * factor));
    ctx.drawImage(image, Math.floor((c.width-w)/2), Math.floor((c.height-h)/2), w, h);
  } else {
    const w = c.width / scale, h = c.height / scale;
    ctx.drawImage(image, (image.width-w)/2, (image.height-h)/2, w, h, 0, 0, c.width, c.height);
  }
  return c;
}

export function rowFor(side, leaf, n) {
  return side === "front" ? leaf : n - 1 - leaf;
}

export function installedLeaf(position, state) {
  if (state.fault && position === state.slot) return position + 1;
  if (state.fault && position === state.slot + 1) return position - 1;
  return position;
}

export function physicalStrip(master, n, side, leaf) {
  const band = master.height / n;
  const y = rowFor(side, leaf, n) * band;
  const c = canvas(band + BLEED, WIDTH);
  const ctx = c.getContext("2d");
  if (side === "front") ctx.setTransform(0, 1, 1, 0, 0, 0);
  else ctx.setTransform(0, 1, -1, 0, c.width, 0);
  ctx.drawImage(master, 0, y, WIDTH, band, 0, 0, WIDTH, band);
  ctx.drawImage(master, 0, y + band - 1, WIDTH, 1, 0, band, WIDTH, BLEED);
  return c;
}

export function placement(pitch, leaf, side) {
  return {
    x: side === "front" ? 181 - pitch : 29 - BLEED / SCALE,
    y: leaf % 2 === 0 ? 18 : 155,
    width: pitch + BLEED / SCALE,
    height: LENGTH
  };
}

const printStyle = `
@page{size:A4 portrait;margin:0}
*{box-sizing:border-box}body{margin:0;background:#e1e0d8;color:#243833;font-family:system-ui,sans-serif}
.guide{max-width:780px;padding:20px;margin:auto}.guide h1{font-size:23px}.guide p{line-height:1.6}
.sheet{width:210mm;height:297mm;margin:8px auto;background:white;break-after:page;position:relative}.sheet:last-child{break-after:auto}
.sheet svg{width:210mm;height:297mm;display:block}.sheet text{font-family:system-ui,sans-serif;fill:#30433f}
@media print{.guide{display:none}.sheet{margin:0}body{background:white}*{print-color-adjust:exact}}
`;

function cropMarks(x, y) {
  let d = "";
  for (const [cx, dx] of [[x,-1],[x+152,1]]) {
    for (const [cy,dy] of [[y,-1],[y+LENGTH,1]]) {
      d += `M${cx+dx},${cy}h${3*dx} M${cx},${cy+dy}v${3*dy} `;
    }
  }
  return `<path d="${d}" stroke="#263a37" stroke-width=".22" fill="none"/>`;
}

export function printLayout(n, pitch, stripURL = () => "") {
  let pages = "";
  for (let leaf = 0; leaf < n; leaf += 2) {
    let rows = "";
    for (let j = leaf; j < leaf + 2; j++) {
      const y = placement(pitch,j,"front").y;
      let strips = "";
      for (const side of SIDES) {
        const geom = placement(pitch, j, side);
        const attrs = Object.entries(geom).map(([k,v]) => `${k}="${v}"`).join(" ");
        strips += `<image data-leaf="${j+1}" data-side="${side}" ${attrs} preserveAspectRatio="none" href="${stripURL(side,j)}"/>`;
      }
      rows += `${strips}${cropMarks(29,y)}<path d="M105,${y-3}v${LENGTH+6}" stroke="#999" stroke-width=".13" stroke-dasharray="1 1.5"/>
      <g font-size="3"><text x="37" y="${y+9}">B · VERSO</text><text x="113" y="${y+9}">A · RECTO</text>
      <text x="37" y="${y+16}">↑ HEAD · ${j+1}/${n}</text><text x="113" y="${y+16}">↑ HEAD · ${j+1}/${n}</text></g>`;
    }
    pages += `<section class="sheet"><svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 210 297">
    <text x="24" y="10" font-size="3.1">EDGE FOLIO / ${leaf/2+1} · ${n/2}　 A4　 100%　 ${pitch} mm</text>${rows}
    <path d="M29,288h50m-50,-2v4m50,-4v4" fill="none" stroke="#233" stroke-width=".22"/><text x="83" y="289" font-size="3">50 mm</text></svg></section>`;
  }
  return `<!doctype html><html lang="zh-CN" data-format="edge-folio-print-1" data-count="${n}" data-pitch="${pitch}"><head><meta charset="utf-8"><title>Edge Folio · 双面书叶印件</title><style>${printStyle}</style></head><body><div class="guide"><h1>双面折叶印件</h1><p>${n} 叶，${n/2} 张 A4。浏览器打印时选择 A4 纵向、单面、实际大小（100%），关闭页眉页脚。先印第一张，量下方标尺应为 50 mm。</p><p>沿四角裁标裁出 152 × 124 mm 的纸片。沿中虚线将空白背面贴合，A、B 留在外侧。保持 HEAD 朝上，A 面朝向自己，将 1 叶叠在最前，第 ${n} 叶在最后；沿折边夹合装订。以每叶 ${pitch} mm 递增露出纸边。翻到另一面反扇，即可看另一图。错装模拟只影响工作台预览。</p><button onclick="print()">打印或另存为 PDF</button></div>${pages}</body></html>`;
}

export function printDocument(masters, n, pitch) {
  return printLayout(n, pitch, (side, leaf) =>
    physicalStrip(masters[side], n, side, leaf).toDataURL("image/png"));
}

// Parse the flat print file as inert XML-compatible markup inside a template.
// No file-provided scripts, CSS, or URLs enter the live document.
export async function verifyPrint(source, masters, n, pitch) {
  const root = document.createElement("template");
  root.innerHTML = source;
  const files = [...root.content.querySelectorAll(".sheet svg")];
  const match = /^<!doctype html><html lang="zh-CN" data-format="edge-folio-print-1" data-count="(\d+)" data-pitch="([\d.]+)">/i.exec(source);
  if (!match || +match[1] !== n || +match[2] !== pitch || files.length !== n/2) {
    throw Error("印件规格与当前工程不符");
  }
  const band = pitch * SCALE;
  let mismatches = 0;
  for (const side of SIDES) {
    const restored = canvas(WIDTH, n*band);
    const ctx = restored.getContext("2d");
    for (let leaf = 0; leaf < n; leaf++) {
      const svg = files[Math.floor(leaf/2)];
      if (svg.getAttribute("viewBox") !== "0 0 210 297" || svg.querySelectorAll("image").length !== 4) throw Error("纸张结构异常");
      const nodes = svg.querySelectorAll(`image[data-side="${side}"][data-leaf="${leaf+1}"]`);
      if (nodes.length !== 1) throw Error("印件叶号重复或缺失");
      const node = nodes[0], geom = placement(pitch, leaf, side);
      const correct = Object.entries(geom).every(([k,v]) => node.hasAttribute(k) && +node.getAttribute(k) === v);
      const url = node.getAttribute("href") || "";
      if (!correct || !/^data:image\/png;base64,[A-Za-z0-9+/=]+$/.test(url)) throw Error("印件条带位置或格式异常");
      const img = await loadImage(url);
      if (img.width !== band+BLEED || img.height !== WIDTH) throw Error("条带像素规格异常");
      const y = rowFor(side, leaf, n)*band;
      if (side === "front") ctx.setTransform(0,1,1,0,0,y);
      else ctx.setTransform(0,-1,1,0,0,y + band + BLEED);
      const trim = side === "front" ? 0 : BLEED;
      ctx.drawImage(img, trim, 0, band, WIDTH, trim, 0, band, WIDTH);
    }
    const got = ctx.getImageData(0,0,WIDTH,n*band).data;
    const expected = masters[side].getContext("2d").getImageData(0,0,WIDTH,n*band).data;
    for (let i=0; i<got.length; i+=4) {
      if (got[i]!==expected[i] || got[i+1]!==expected[i+1] || got[i+2]!==expected[i+2] || got[i+3]!==expected[i+3]) mismatches++;
    }
  }
  // Numeric SVG attributes cannot reveal transforms on ancestors, CSS translations,
  // altered crop paths or print-specific styles. Verify the complete supported
  // print template separately, allowing only the strip payloads and line endings to vary.
  const layout = source.replace(/ href="data:image\/png;base64,[A-Za-z0-9+/=]+"/g, ' href=""').replace(/\r\n?/g, "\n");
  if (layout !== printLayout(n, pitch)) throw Error("印件版式已更改：条带位移、裁标或打印样式与标准纸样不符");
  return {mismatches, total:WIDTH*n*band*2};
}
