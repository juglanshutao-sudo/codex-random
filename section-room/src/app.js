(() => {
  'use strict';
  const n = 192;
  const totalViews = 90;
  const $ = id => document.getElementById(id);
  const initialStep = 4;
  const sessions = new Map();
  let samples;
  const models = new Map();
  let specimen, model, sum, reconstruction, preview;
  let errorText;
  let angle = 26;
  let mode = 'recon';
  let timer = null;
  let renderFrame = 0;
  let feedback = '';

  function currentModel(item) {
    if (!models.has(item.id)) models.set(item.id, Specimens.make(item.id, n));
    return models.get(item.id);
  }

  function collect(deg) {
    if (samples.has(deg)) return;
    const projection = deg === angle && preview ? preview : Tomo.project(model, n, deg);
    samples.set(deg, projection);
    Tomo.accumulate(sum, n, Tomo.filter(projection), deg);
  }

  function refreshImage() {
    reconstruction = Tomo.image(sum, samples.size);
    if (samples.size === 0) {
      errorText = '—';
      return;
    }
    let squaredError = 0;
    for (let i = 0; i < model.length; i++) squaredError += (reconstruction[i] - model[i]) ** 2;
    errorText = Math.sqrt(squaredError / model.length).toFixed(3);
  }

  function setAngle(deg) {
    angle = deg;
    $('angle').value = String(angle);
    $('angle').style.setProperty('--position', (angle / 178 * 100) + '%');
    preview = samples.get(angle) || Tomo.project(model, n, angle);
  }

  function pause() {
    if (timer !== null) clearInterval(timer);
    timer = null;
  }

  function paint() {
    const viewingModel = mode === 'model';
    $('empty').hidden = samples.size > 0 || viewingModel;
    $('scope').setAttribute('aria-label', specimen.name + (viewingModel ? '数学模型原貌' : '重建切面，已采集' + samples.size + '个角度'));
    ScopeRender.scope($('scope'), viewingModel ? model : reconstruction, n, angle, mode);
    ScopeRender.profile($('profile'), preview);
    ScopeRender.sinogram($('sinogram'), samples, angle);
  }

  function schedulePaint() {
    if (renderFrame) return;
    renderFrame = requestAnimationFrame(() => {
      renderFrame = 0;
      paint();
    });
  }

  function update() {
    const running = timer !== null;
    const complete = samples.size === totalViews;
    const acquired = samples.has(angle);
    $('angle-value').textContent = angle + '°';
    $('measured').textContent = acquired ? '已采集' : '待采集';
    $('capture').disabled = acquired || running;
    $('capture-label').textContent = acquired ? '此角度已采集' : '采集此角度';
    $('scan').disabled = complete;
    $('scan-label').textContent = complete ? '扫描完成' : running ? '暂停扫描' : '连续扫描';
    $('scan-icon').setAttribute('href', complete ? '#i-check' : running ? '#i-pause' : '#i-play');
    $('reset').disabled = samples.size === 0 && !running;
    $('save').disabled = mode === 'recon' && samples.size === 0;
    $('count').textContent = samples.size;
    $('recon-view').setAttribute('aria-pressed', mode === 'recon');
    $('model-view').setAttribute('aria-pressed', mode === 'model');
    $('rmse').textContent = errorText;
    if ($('feedback').textContent !== feedback) $('feedback').textContent = feedback;
    schedulePaint();
  }

  function choose(item) {
    pause();
    if (specimen) sessions.set(specimen.id, { samples, sum, mode, angle });
    specimen = item;
    model = currentModel(item);
    const previous = sessions.get(item.id);
    preview = null;
    if (previous) {
      samples = previous.samples;
      sum = previous.sum;
      mode = previous.mode;
      setAngle(previous.angle);
      feedback = '已恢复这件标本的采集记录。';
    } else {
      sum = new Float64Array(n * n);
      samples = new Map();
      mode = 'recon';
      // Start halfway around the 2° grid, with 45 actual evenly spaced projections.
      for (let deg = 0; deg < 180; deg += initialStep) collect(deg);
      setAngle(26);
      feedback = '已载入 45 个角度，可继续扫描。';
    }
    refreshImage();
    const number = String(Specimens.items.indexOf(item) + 1).padStart(2, '0');
    $('plate-code').textContent = 'PLATE ' + number;
    $('spec-name').textContent = item.name;
    $('spec-en').textContent = item.en;
    document.querySelectorAll('.specimen').forEach(button => {
      button.setAttribute('aria-pressed', button.dataset.specimen === item.id);
    });
    update();
  }

  function scanStep() {
    const next = Tomo.nextAngle(samples.keys());
    if (next !== null) {
      setAngle(next);
      collect(next);
      refreshImage();
    }
    if (samples.size === totalViews) {
      pause();
      feedback = '90 个角度已齐，可与模型原貌对照。';
    }
    update();
  }

  function beginOrPause() {
    if (timer !== null) {
      pause();
      feedback = '扫描暂停，可调整角度或继续扫描。';
      update();
      return;
    }
    if (samples.size === totalViews) return;
    mode = 'recon';
    feedback = '正在补齐不同方向的投影。';
    timer = setInterval(scanStep, 110);
    scanStep();
  }

  $('scan').addEventListener('click', beginOrPause);
  $('capture').addEventListener('click', () => {
    collect(angle);
    refreshImage();
    mode = 'recon';
    feedback = samples.size === totalViews ? '90 个角度已齐，可与模型原貌对照。' : '已加入 ' + angle + '° 投影，切面已更新。';
    update();
  });
  $('angle').addEventListener('input', event => {
    pause();
    setAngle(Number(event.target.value));
    feedback = samples.has(angle) ? '这个角度的投影已记入切面。' : '当前曲线为预览，采集后将计入切面。';
    update();
  });
  $('reset').addEventListener('click', () => {
    pause();
    samples.clear();
    sum.fill(0);
    refreshImage();
    mode = 'recon';
    setAngle(angle);
    feedback = '记录已清空。先采一个角度，观察条纹。';
    update();
  });
  for (const [id, value] of [['recon-view', 'recon'], ['model-view', 'model']]) {
    $(id).addEventListener('click', () => {
      mode = value;
      if (value === 'model') {
        pause();
        feedback = specimen.note;
      } else {
        feedback = samples.size ? '当前切面由 ' + samples.size + ' 个方向的投影重建。' : '采一个角度，开始重建。';
      }
      update();
    });
  }

  function makeSwatch(item) {
    const size = 96;
    const data = Specimens.make(item.id, size);
    const canvas = document.createElement('canvas');
    canvas.setAttribute('aria-hidden', 'true');
    canvas.width = canvas.height = size;
    const ctx = canvas.getContext('2d');
    const out = ctx.createImageData(size, size);
    for (let i = 0; i < data.length; i++) {
      const val = data[i];
      if (val <= 0) continue;
      const offset = 4 * i;
      out.data[offset] = 78;
      out.data[offset + 1] = 61;
      out.data[offset + 2] = 41;
      out.data[offset + 3] = Math.min(240, 46 + 220 * Math.sqrt(val));
    }
    ctx.putImageData(out, 0, 0);
    return canvas;
  }

  for (const [index, item] of Specimens.items.entries()) {
    const button = document.createElement('button');
    button.className = 'specimen';
    button.dataset.specimen = item.id;
    button.setAttribute('aria-label', '选择标本：' + item.name);
    const label = document.createElement('span');
    label.className = 'caption';
    const cn = document.createElement('b'), en = document.createElement('small');
    cn.textContent = item.name;
    en.textContent = item.en;
    en.lang = 'en';
    label.append(cn, en);
    const num = document.createElement('span');
    num.className = 'num';
    num.textContent = String(index + 1).padStart(2, '0');
    button.append(makeSwatch(item), label, num);
    button.addEventListener('click', () => {
      if (specimen.id !== item.id) choose(item);
    });
    $('specimens').append(button);
  }

  function exportPlate() {
    const viewingModel = mode === 'model';
    if (!viewingModel && samples.size === 0) return;
    pause();
    const canvas = document.createElement('canvas');
    canvas.width = 960;
    canvas.height = 900;
    const ctx = canvas.getContext('2d');
    ctx.fillStyle = '#f5f2e9';
    ctx.fillRect(0, 0, 960, 900);
    ctx.fillStyle = '#263026';
    ctx.font = 'bold 36px serif';
    ctx.fillText('透物室  /  ' + specimen.name, 40, 58);
    ctx.font = '19px monospace';
    ctx.fillText('SECTION ROOM   /   ' + specimen.en.toUpperCase(), 40, 92);
    const field = document.createElement('canvas');
    field.style.cssText = 'position:fixed;left:-2000px;top:0;width:880px;height:642px;visibility:hidden';
    document.body.append(field);
    try {
      ScopeRender.scope(field, viewingModel ? model : reconstruction, n, angle, mode);
      ctx.drawImage(field, 40, 116, 880, 642);
    } finally {
      field.remove();
    }
    ctx.fillStyle = '#263026';
    ctx.font = '20px sans-serif';
    ctx.fillText((viewingModel ? '模型原貌' : '重建切面') + '   /   ' + samples.size + ' 个角度   /   当前探测角 ' + angle + '°', 40, 799);
    ctx.textAlign = 'right';
    ctx.fillText('RMSE   ' + errorText, 920, 799);
    ctx.textAlign = 'left';
    ctx.font = '16px monospace';
    ctx.fillText('0°', 40, 863);
    ctx.fillText('178°', 876, 863);
    for (let i = 0; i < totalViews; i++) {
      ctx.fillStyle = samples.has(i * 2) ? '#a3532f' : '#d8d7ca';
      ctx.fillRect(40 + i * 9.8, 817, 7.4, 17);
    }
    const fileName = 'section-room-' + specimen.id + '-' + mode + '-' + samples.size + 'views.png';
    canvas.toBlob(blob => {
      if (!blob) {
        feedback = '图像保存失败，请重试。';
      } else {
        const url = URL.createObjectURL(blob);
        const link = document.createElement('a');
        link.href = url;
        link.download = fileName;
        document.body.append(link);
        link.click();
        link.remove();
        setTimeout(() => URL.revokeObjectURL(url), 30000);
        feedback = '切片已生成，可在浏览器下载记录中查看。';
      }
      update();
    }, 'image/png');
    update();
  }
  $('save').addEventListener('click', exportPlate);
  $('guide-open').addEventListener('click', () => {
    if (timer !== null) {
      pause();
      feedback = '扫描已暂停。';
      update();
    }
    $('guide').showModal();
  });
  $('guide-close').addEventListener('click', () => $('guide').close());
  $('guide').addEventListener('click', event => {
    const box = $('guide').getBoundingClientRect();
    if (event.target === $('guide') && (event.clientX < box.left || event.clientX > box.right || event.clientY < box.top || event.clientY > box.bottom)) $('guide').close();
  });
  document.addEventListener('visibilitychange', () => {
    if (document.hidden && timer !== null) {
      pause();
      feedback = '扫描已暂停。';
      update();
    }
  });
  choose(Specimens.items[0]);
  const resize = new ResizeObserver(schedulePaint);
  for (const id of ['scope', 'profile', 'sinogram']) resize.observe($(id));
})();
