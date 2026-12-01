(() => {
  "use strict";
  const $ = selector => document.querySelector(selector);
  const canvas = $("#surface");
  const ctx = canvas.getContext("2d");
  const stage = $("#stage");
  const widthInput = $("#width");
  const views = [...document.querySelectorAll("[data-view]")];
  const library = $("#library");
  const samples = new Map();
  const workerText = $("#worker-source").textContent;
  const workerUrl = URL.createObjectURL(new Blob([workerText], {type: "text/javascript"}));

  let active = null;
  let mode = "paths";
  let painting = false;
  let draft = null;
  let cursor = null;
  let worker = null;
  let loadVersion = 0;
  let loading = false;
  let pendingDraw = 0;
  let resultCache = null;
  let imported = null;
  let noticeVersion = 0;

  function beginNotice(message) {
    $("#status").textContent = message;
    return ++noticeVersion;
  }
  function updateNotice(version, message) {
    if (version === noticeVersion) $("#status").textContent = message;
  }
  function isReady() { return Boolean(active && active.ranks && !loading); }
  function outputWidth() { return Math.max(1, Math.round(active.w * active.percent / 100)); }

  function sync() {
    const ready = isReady();
    const hasInk = Boolean(active?.strokes.length);
    stage.dataset.ready = String(ready);
    stage.dataset.view = mode;
    stage.dataset.painting = String(painting);
    canvas.style.touchAction = painting ? "none" : "auto";
    canvas.style.cursor = painting ? "crosshair" : "";
    canvas.tabIndex = painting ? 0 : -1;
    canvas.setAttribute("aria-label", painting ? "在原片上绘制保护区域。方向键移动，空格盖印。" : "照片预览");
    $("#export").disabled = !ready;
    $("#undo").disabled = !hasInk || loading;
    $("#clear").disabled = !hasInk || loading;
    $("#brush").disabled = !active || loading;
    $("#brush").setAttribute("aria-pressed", String(painting));
    $("#brush-options").hidden = !painting;
    $("#brush span").textContent = painting ? "结束涂抹" : "涂抹保护区";
    widthInput.disabled = !active || loading;
    views.forEach(button => {
      button.setAttribute("aria-pressed", String(button.dataset.view === mode));
      button.disabled = !active || loading;
    });
    for (const button of library.querySelectorAll("button.sample")) {
      button.setAttribute("aria-pressed", String(button.dataset.key === active?.key));
    }
    if (!active) return;
    widthInput.value = active.percent;
    widthInput.style.setProperty("--progress", (active.percent - 55) / 45 * 100 + "%");
    $("#width-value").textContent = active.percent + "%";
    $("#pixel-size").textContent = outputWidth() + " × " + active.h + " px";
    $("#cuts").textContent = String(active.w - outputWidth());
    $("#source-caption").textContent = active.title;
    const brushInfo = $("#brush-info");
    if (brushInfo) brushInfo.textContent = hasInk ? "已保留 " + active.strokes.length + " 笔保护标记" : "尚未标记";
    $("#view-note").textContent = painting ? "在原片上涂抹想保留的区域。" :
      mode === "paths" ? (active.w === outputWidth() ? "原始画幅，当前未移除像素。" : "亮金线为抽样切缝，浅褐色为其余待移除像素。") :
      mode === "crop" ? "从原片左右等量裁去，输出尺寸与重构结果相同。" :
      "剩余像素按原有顺序拼合，画面高度保持不变。";
  }

  function requestDraw() {
    if (!pendingDraw) pendingDraw = requestAnimationFrame(() => {
      pendingDraw = 0;
      draw();
    });
  }

  function setSize(w, h) {
    if (canvas.width !== w || canvas.height !== h) {
      canvas.width = w;
      canvas.height = h;
    }
    canvas.style.setProperty("--photo-ratio", String(w / h));
  }

  function resultPixels() {
    const cuts = active.w - outputWidth();
    if (resultCache?.ranks === active.ranks && resultCache.cuts === cuts) return resultCache.pixels;
    const pixels = Atlas.render(active.pixels, active.w, active.h, active.ranks, cuts);
    resultCache = {ranks: active.ranks, cuts, pixels};
    return pixels;
  }

  function basePhoto(w, h) {
    setSize(w, h);
    ctx.drawImage(active.photoCanvas, 0, 0);
  }

  function paintOverlay() {
    if (active.strokes.length) ctx.drawImage(active.inkCanvas, 0, 0);
    if (draft?.points.length) {
      ctx.save();
      const pts = draft.points;
      ctx.strokeStyle = ctx.fillStyle = "rgba(91, 234, 197, .62)";
      ctx.lineJoin = ctx.lineCap = "round";
      ctx.lineWidth = draft.radius * 2;
      ctx.beginPath();
      if (pts.length === 1) {
        ctx.arc(pts[0].x, pts[0].y, draft.radius, 0, 2 * Math.PI);
        ctx.fill();
      } else {
        ctx.moveTo(pts[0].x, pts[0].y);
        for (const p of pts.slice(1)) ctx.lineTo(p.x, p.y);
        ctx.stroke();
      }
      ctx.restore();
    }
    if (cursor) {
      ctx.beginPath();
      ctx.arc(cursor.x, cursor.y, cursor.radius, 0, 2 * Math.PI);
      ctx.lineWidth = 2.4; ctx.strokeStyle = "#222"; ctx.stroke();
      ctx.lineWidth = 1; ctx.strokeStyle = "#fff"; ctx.stroke();
    }
  }

  function seamMap(cuts) {
    const {w,h,ranks} = active;
    const overlay = new ImageData(w,h);
    const colors = new Uint32Array(overlay.data.buffer);
    // Populate a tiny palette through RGBA bytes, independent of machine endianness.
    const palette = new Uint32Array(new Uint8ClampedArray([255,182,108,62, 255,222,147,220]).buffer);
    const highlights = new Uint8Array(cuts + 1);
    const lines = Math.min(cuts, 9);
    for (let i = 1; i <= lines; i++) highlights[Math.ceil(i * cuts / lines)] = 1;
    for (let i = 0; i < ranks.length; i++) {
      const rank = ranks[i];
      if (rank && rank <= cuts) colors[i] = palette[highlights[rank]];
    }
    active.mapCtx.putImageData(overlay,0,0);
    ctx.drawImage(active.mapCanvas,0,0);
  }

  function draw() {
    if (!active) return;
    const {w,h} = active;
    const target = outputWidth();
    if (painting || mode === "paths") {
      basePhoto(w,h);
      if (painting) paintOverlay();
      else if (active.ranks) {
        if (target < w) seamMap(w - target);
        if (active.strokes.length) ctx.drawImage(active.inkCanvas,0,0);
      }
    } else if (mode === "crop") {
      setSize(target,h);
      ctx.drawImage(active.photoCanvas, Math.floor((w-target)/2), 0, target, h, 0, 0, target, h);
    } else if (active.ranks) {
      setSize(target,h);
      ctx.putImageData(new ImageData(resultPixels(),target,h),0,0);
    } else {
      basePhoto(w,h);
    }
  }

  function stopCalculation() {
    if (worker) worker.terminate();
    worker = null;
  }

  function calculate() {
    stopCalculation();
    resultCache = null;
    active.ranks = null;
    sync(); draw();
    const notice = beginNotice("正在寻找低能量切缝…");
    let lastQuarter = 0;
    const photo = active;
    let task;
    function fail() {
      if (active !== photo || (task && worker !== task)) return;
      stopCalculation();
      updateNotice(notice, "切缝计算中断。重新选择这幅照片即可重试。");
      sync();
    }
    try {
      task = worker = new Worker(workerUrl);
      task.onmessage = event => {
        if (worker !== task || active !== photo) return;
        const {ranks, error} = event.data;
        if (error) return fail();
        if (!ranks) {
          const quarter = Math.floor(event.data.progress / event.data.total * 4);
          if (quarter > lastQuarter && quarter < 4) {
            lastQuarter = quarter;
            updateNotice(notice, "正在寻找切缝 · " + quarter * 25 + "%");
          }
          return;
        }
        photo.ranks = ranks;
        stopCalculation();
        sync(); draw();
        updateNotice(notice, "切缝已就绪");
      };
      task.onerror = fail;
      task.postMessage({pixels: photo.pixels, w: photo.w, h: photo.h,
        mask: photo.strokes.length ? photo.mask : null, maxCuts: photo.w - Math.max(1,Math.round(photo.w * .55))});
    } catch { fail(); }
  }

  function updateInk(addedStroke = null) {
    const {w,h,mask} = active;
    if (addedStroke) {
      Brush.rasterize(mask,w,h,addedStroke);
    } else {
      mask.fill(0);
      for (const stroke of active.strokes) Brush.rasterize(mask,w,h,stroke);
    }
    const ink = new ImageData(w,h);
    for (let i = 0; i < mask.length; i++) if (mask[i]) {
      const p = i * 4;
      ink.data[p] = 89; ink.data[p+1] = 233; ink.data[p+2] = 196; ink.data[p+3] = 130;
    }
    active.inkCanvas.getContext("2d").putImageData(ink,0,0);
    calculate();
  }

  const brush = Brush.attach(canvas, {
    isEnabled: () => Boolean(painting && active && !loading),
    getRadius: () => Number($("#brush-size").value),
    onPreview(s, c) { draft=s; cursor=c; requestDraw(); },
    onCommit(s) {
      if (!active || !painting || loading) return;
      active.strokes.push(s);
      updateInk(s);
    }
  });

  function offBrush() {
    brush.reset();
    draft = cursor = null;
    painting = false;
  }

  $("#brush").addEventListener("click", () => {
    if (painting) offBrush();
    else { painting = true; mode = "paths"; }
    sync(); draw();
    if (painting) {
      canvas.focus({preventScroll: true});
      canvas.scrollIntoView({block: "nearest"});
    }
  });
  $("#undo").addEventListener("click", () => {
    if (!active.strokes.length) return;
    active.strokes.pop(); updateInk();
  });
  $("#clear").addEventListener("click", () => {
    if (!active.strokes.length) return;
    active.strokes.length = 0; updateInk();
  });
  $("#brush-size").addEventListener("input", () => {
    if (cursor) cursor = {...cursor, radius: Number($("#brush-size").value)};
    requestDraw();
  });
  for (const button of views) button.addEventListener("click", () => {
    offBrush(); mode = button.dataset.view; sync(); draw();
  });
  widthInput.addEventListener("input", () => {
    if (!active) return;
    active.percent = Number(widthInput.value);
    sync(); draw();
  });

  function bufferCanvas(w,h) {
    const c = document.createElement("canvas");
    c.width = w; c.height = h;
    return c;
  }

  async function decode(record) {
    const img = new Image();
    img.src = record.src;
    await img.decode();
    const ow = img.naturalWidth, oh = img.naturalHeight;
    const factor = Math.min(1,640/ow,480/oh);
    const w = Math.max(1, Math.round(ow*factor)), h = Math.max(1,Math.round(oh*factor));
    if (w < 2) throw new Error("图片太窄，工作图像至少需要两列像素。");
    const photoCanvas = bufferCanvas(w,h);
    const context = photoCanvas.getContext("2d",{willReadFrequently:true});
    context.fillStyle = "#fff";
    context.fillRect(0,0,w,h);
    context.drawImage(img,0,0,w,h);
    const pixels = context.getImageData(0,0,w,h).data;
    const mapCanvas = bufferCanvas(w,h);
    return {...record,w,h,pixels,photoCanvas,mapCanvas,mapCtx:mapCanvas.getContext("2d"),
      inkCanvas:bufferCanvas(w,h),mask:new Uint8Array(w*h),ranks:null,strokes:[],percent:78};
  }

  async function select(record) {
    const version = ++loadVersion;
    offBrush();
    loading = true;
    sync();
    const notice = beginNotice("正在读取照片…");
    try {
      const photo = samples.get(record.key) || await decode(record);
      if (version !== loadVersion) return;
      if (record.key.startsWith("local-")) {
        if (imported && imported.key !== record.key) {
          samples.delete(imported.key);
          URL.revokeObjectURL(imported.src);
          library.querySelector('[data-local]')?.remove();
        }
        if (!imported || imported.key !== record.key) {
          imported = record;
          addSample(record,true);
        }
      }
      samples.set(record.key,photo);
      stopCalculation();
      active = photo;
      loading = false;
      resultCache = null;
      mode = "paths";
      sync(); draw();
      if (!photo.ranks) calculate();
      else updateNotice(notice, "切缝已就绪");
    } catch (err) {
      if (version !== loadVersion) return;
      loading = false;
      sync(); draw();
      updateNotice(notice, err.message?.includes("两列") ? err.message : "无法读取这张照片。请选择有效的 JPG、PNG 或 WebP。");
    } finally {
      if (record.key.startsWith("local-") && record !== imported) URL.revokeObjectURL(record.src);
    }
  }

  function addSample(record,isLocal=false) {
    const b = document.createElement("button");
    b.type="button"; b.className="sample"; b.dataset.key=record.key;
    if (isLocal) b.dataset.local="true";
    b.setAttribute("aria-pressed","false");
    const img=document.createElement("img");
    img.alt=""; img.src=record.src;
    const label=document.createElement("span"); label.textContent=record.title;
    b.title=record.title;
    b.append(img,label); b.addEventListener("click",()=>select(record)); library.append(b);
  }
  for (const record of PHOTOS) addSample(record);
  let fileSequence = 0;
  $("#import-mobile")?.addEventListener("click", () => $("#file").click());
  $("#file").addEventListener("change", e => {
    const f = e.target.files?.[0];
    e.target.value = "";
    if (!f) return;
    if (!/^(image\/(jpeg|png|webp))$/i.test(f.type) && !(f.type === "" && /\.(jpe?g|png|webp)$/i.test(f.name))) {
      beginNotice("请选择 JPG、PNG 或 WebP 照片。"); return;
    }
    if (f.size > 32*1024*1024) { beginNotice("照片超过 32 MiB，请先缩小再导入。"); return; }
    select({key:"local-"+(++fileSequence),title:f.name,src:URL.createObjectURL(f)});
  });

  $("#export").addEventListener("click", () => {
    if (!isReady()) return;
    const w = outputWidth(), h = active.h;
    const c = bufferCanvas(w,h);
    c.getContext("2d").putImageData(new ImageData(resultPixels(),w,h),0,0);
    const photo = active;
    const notice = beginNotice("正在编码 PNG…");
    const title = active.title.replace(/\.[a-z0-9]{2,5}$/i,"");
    c.toBlob(async blob => {
      if (!blob) { updateNotice(notice, "PNG 导出失败，请重试。"); return; }
      if (photo.author) {
        try { blob = await PngCredit.attach(blob, photo); }
        catch { updateNotice(notice, "无法写入照片署名，请重试。"); return; }
      }
      const url=URL.createObjectURL(blob), a=document.createElement("a");
      a.href=url; a.download=title+"-"+w+"x"+h+".png";
      document.body.append(a); a.click(); a.remove();
      setTimeout(()=>URL.revokeObjectURL(url),30000);
      updateNotice(notice, "已生成重构图 PNG · "+w+" × "+h+" px");
    },"image/png");
  });

  const guide=$("#guide");
  $("#help").addEventListener("click",()=>guide.showModal());
  $("#close-help").addEventListener("click",()=>guide.close());
  guide.addEventListener("click",e=>{ if (e.target===guide) {
    const b=guide.getBoundingClientRect();
    if (e.clientX<b.left || e.clientX>b.right || e.clientY<b.top || e.clientY>b.bottom) guide.close();
  }});
  const credits=document.createElement("details");
  const summary=document.createElement("summary"); summary.textContent="示例照片与授权"; credits.append(summary);
  for (const p of PHOTOS) {
    const line=document.createElement("p");
    const source=document.createElement("a"); source.href=p.url; source.textContent=p.original;
    const license=document.createElement("a"); license.textContent=p.license;
    license.href=p.license === "公有领域" ? p.url+"#Licensing" : "https://creativecommons.org/licenses/by-sa/3.0/";
    for (const a of [source,license]) { a.target="_blank"; a.rel="noopener noreferrer"; }
    line.append(source," · "+p.author+" · ",license); credits.append(line);
  }
  const notice=document.createElement("p");
  notice.textContent="示例已裁切、缩放并转码。分享由前两幅照片生成的图像时，请保留署名，注明改动，并使用相同许可。";
  credits.append(notice);
  (guide.querySelector("[data-credits]") || guide.querySelector("article") || guide).append(credits);
  select(PHOTOS[0]);
})();
