(() => {
  'use strict';
  const $ = id => document.getElementById(id);
  const catalog = PolarSpecimens.catalog;
  const model = PolarState.create(catalog);
  const field = $('field');
  const angleControl = $('analyzer');
  const controls = {axis: $('axis'), gain: $('gain')};
  const storeMessages = {
    ready: '本地工作台就绪', saved: '已保存至本机',
    recovered: '存档异常，已恢复可用样片', unavailable: '存储不可用，仍可导出'
  };
  const namespace = 'http://www.w3.org/2000/svg';
  let prepared, lastGroups, pendingFrame = 0, drag, flashId, flashTimer, noticeTimer, lastPicker = '';
  const two = value => String(value).padStart(2, '0');
  const number = scene => two(catalog.indexOf(scene) + 1);

  function notify(message) {
    clearTimeout(noticeTimer);
    $('notice').textContent = message;
    noticeTimer = setTimeout(() => { $('notice').textContent = ''; }, 2300);
  }

  function buildDial() {
    for (let i = 0; i <= 48; i++) {
      const a = (-110 + i * 220 / 48) * Math.PI / 180;
      const tick = document.createElementNS(namespace, 'line');
      const outer = 89, inner = i % 6 === 0 ? 75 : i % 3 === 0 ? 79 : 83;
      for (const [suffix, r] of [['1', inner], ['2', outer]]) {
        tick.setAttribute('x' + suffix, 100 + Math.sin(a) * r);
        tick.setAttribute('y' + suffix, 96 - Math.cos(a) * r);
      }
      tick.setAttribute('stroke-width',i % 6 === 0 ? '2' : '1.2');
      $('ticks').append(tick);
    }
  }

  function buildCards() {
    for (const scene of catalog) {
      const btn = document.createElement('button');
      btn.className = 'card';
      btn.dataset.scene = scene.id;
      const thumb = document.createElement('canvas');
      thumb.setAttribute('aria-hidden', 'true');
      PolarRender.paint(thumb, PolarRender.prepare(scene.groups, 200, 120), 90);
      const label = document.createElement('span');
      label.className = 'card-text';
      label.innerHTML = '<span class="sample-meta">SLIDE ' + number(scene) + '</span><strong></strong>';
      const title = label.querySelector('strong');
      title.textContent = scene.name;
      const en = document.createElement('i');
      en.textContent = scene.en;
      title.append(en);
      btn.append(thumb, label);
      btn.insertAdjacentHTML('beforeend','<svg class="active-mark" aria-hidden="true"><use href="#check"/></svg>');
      btn.addEventListener('click', () => {
        cancelDrag();
        model.selectScene(scene.id);
        flashId = null;
        sync();
        // Keep the field within reach after browsing the shelf on a narrow screen.
        if (matchMedia('(max-width:780px)').matches) $('view').scrollIntoView({block: 'start'});
      });
      $('cards').append(btn);
    }
  }

  function outline(ctx, group) {
    if (!group) return;
    ctx.save();
    ctx.scale(field.width / 800, field.height / 480);
    ctx.translate(group.dx, group.dy);
    ctx.lineWidth = 1.1;
    ctx.strokeStyle = '#edfadd';
    ctx.shadowColor = '#172019';
    ctx.shadowBlur = 2;
    for (const {p} of group.shapes) {
      if (!p.length) continue;
      ctx.beginPath();
      ctx.moveTo(...p[0]);
      for (let j=1; j<p.length; j++) ctx.lineTo(...p[j]);
      ctx.closePath();
      ctx.stroke();
    }
    ctx.restore();
  }

  let locatedGroups, locatedId;
  function locateHandle() {
    if (locatedGroups === model.groups && locatedId === model.selected) return;
    locatedGroups = model.groups;
    locatedId = model.selected;
    const group = locatedGroups.find(g => g.id === locatedId);
    const handle = $('film-handle');
    let best = null, maxArea = 0;
    for (const {p} of group?.shapes || []) {
      // Choose an exposed facet. Its polygon centre can be occluded by a later film.
      let twiceArea = 0, cx = 0, cy = 0;
      for (let i = 0; i < p.length; i++) {
        const a = p[i], b = p[(i+1)%p.length], cross = a[0]*b[1] - a[1]*b[0];
        twiceArea += cross;
        cx += (a[0]+b[0])*cross;
        cy += (a[1]+b[1])*cross;
      }
      if (Math.abs(twiceArea) <= maxArea) continue;
      const x = cx/(3*twiceArea) + group.dx, y = cy/(3*twiceArea) + group.dy;
      if (x<8 || x>792 || y<8 || y>472 || PolarRender.hitTest(locatedGroups,x,y) !== locatedId) continue;
      maxArea = Math.abs(twiceArea);
      best = [x,y];
    }
    handle.hidden = !best;
    if (best) {
      handle.style.left = (best[0]/8) + '%';
      handle.style.top = (best[1]/4.8) + '%';
    }
  }

  function draw() {
    pendingFrame = 0;
    const bounds = field.getBoundingClientRect();
    const ratio = Math.min(window.devicePixelRatio || 1, 1.6);
    const width = Math.max(1, Math.min(1440, Math.round(bounds.width * ratio)));
    const height = Math.max(1, Math.round(width * .6));
    if (lastGroups !== model.groups || !prepared || prepared.width !== width) {
      lastGroups = model.groups;
      prepared = PolarRender.prepare(lastGroups, width, height);
    }
    PolarRender.paint(field, prepared, model.angle);
    $('field-wrap').parentElement.style.backgroundColor = 'rgb(' + PolarRender.fieldColor(model.angle).join(',') + ')';
    locateHandle();
    if (flashId) outline(field.getContext('2d'), model.groups.find(g => g.id === flashId));
  }
  function schedule() {
    if (!pendingFrame) pendingFrame = requestAnimationFrame(draw);
  }
  function flash(id) {
    clearTimeout(flashTimer);
    flashId = id;
    schedule();
    flashTimer = setTimeout(() => { flashId = null; schedule(); }, 750);
  }

  function setRange(input, value) {
    input.value = value;
    const proportion = (value - Number(input.min)) / (Number(input.max) - Number(input.min));
    input.style.setProperty('--position', (100 * proportion) + '%');
  }
  function sync() {
    const scene = model.scene, angle = model.angle;
    const group = model.groups.find(g => g.id === model.selected);
    const groupList = scene.id + ':' + model.groups.map(g => g.id).join(',');
    if (groupList !== lastPicker) {
      lastPicker = groupList;
      $('group').replaceChildren(...model.groups.map(g => new Option(g.name, g.id)));
    }
    $('group').value = model.selected;
    setRange(angleControl,angle);
    $('angle-value').firstChild.nodeValue = String(angle);
    const parallel = angle === 0 || angle === 180;
    $('mode-label').textContent = angle === 90 ? '正交偏振' : parallel ? '平行偏振' : '斜交偏振';
    $('view-type').textContent = angle === 90 ? 'CROSSED POLARS' : parallel ? 'PARALLEL POLARS' : 'OBLIQUE POLARS';
    const theta = -110 + angle / 180 * 220;
    $('indicator').setAttribute('transform','rotate(' + theta + ' 100 96)');
    [...$('ticks').children].forEach((tick,i) => tick.setAttribute('stroke',i <= angle / 180 * 48 + .01 ? '#c5e8a3' : '#56604f'));
    $('moving-axis').setAttribute('transform','rotate(' + -angle + ' 25 25)');
    for (const [key, input] of Object.entries(controls)) {
      input.disabled = !group;
      if (group) setRange(input, group[key]);
    }
    $('axis-value').textContent = group ? (group.axis > 0 ? '+' : '') + Math.round(group.axis) + '°' : '—';
    $('gain-value').textContent = group ? group.gain.toFixed(2) + '×' : '—';
    $('spec-num').textContent = number(scene);
    $('spec-name').textContent = scene.name;
    $('spec-en').textContent = scene.en;
    $('field-code').textContent = 'PL / ' + number(scene);
    $('group').disabled = !group;
    $('undo').disabled = !model.canUndo;
    $('add-strip').disabled = !model.canAdd;
    $('remove-strip').disabled = !model.canRemove;
    const store = $('store-state');
    const message = storeMessages[model.status];
    if (store.textContent !== message) store.textContent = message;
    store.classList.toggle('issue', ['recovered', 'unavailable'].includes(model.status));
    for (const btn of $('cards').children) btn.setAttribute('aria-pressed', String(btn.dataset.scene === scene.id));
    schedule();
  }

  function localPoint(event) {
    const r = field.getBoundingClientRect();
    return [(event.clientX-r.left)*800/r.width, (event.clientY-r.top)*480/r.height];
  }
  field.addEventListener('pointerdown', event => {
    if (event.button !== 0 || !event.isPrimary) return;
    const [x,y] = localPoint(event);
    const id = PolarRender.hitTest(model.groups,x,y);
    if (!id) return;
    field.focus({preventScroll:true});
    model.selectGroup(id);
    const g = model.groups.find(g => g.id === id);
    drag = {pointer:event.pointerId,id,x,y,dx:g.dx,dy:g.dy};
    model.begin();
    field.setPointerCapture(event.pointerId);
    flash(id);
    sync();
  });
  field.addEventListener('pointermove', event => {
    if (!drag || event.pointerId !== drag.pointer) return;
    const [x,y] = localPoint(event);
    if (Math.abs(x-drag.x) + Math.abs(y-drag.y) < 1) return;
    flashId = null;
    model.updateGroup(drag.id,{dx:Math.round(drag.dx + x - drag.x),dy:Math.round(drag.dy + y - drag.y)});
    schedule();
  });
  function cancelDrag(event) {
    if (!drag || (event && event.pointerId !== drag.pointer)) return;
    drag = null;
    model.end();
    sync();
  }
  for (const name of ['pointerup','pointercancel','lostpointercapture']) field.addEventListener(name,cancelDrag);
  field.addEventListener('keydown', event => {
    const directions = {ArrowUp:[0,-1],ArrowRight:[1,0],ArrowDown:[0,1],ArrowLeft:[-1,0]};
    const d = directions[event.key];
    if (!d || event.altKey || event.ctrlKey || event.metaKey) return;
    event.preventDefault();
    const g = model.groups.find(group => group.id === model.selected);
    if (!g) return;
    const step = event.shiftKey ? 10 : 1;
    model.updateGroup(g.id,{dx:g.dx+d[0]*step,dy:g.dy+d[1]*step});
    sync();
  });

  for (const input of [angleControl, ...Object.values(controls)]) {
    input.addEventListener('pointerdown', () => model.begin());
    for (const name of ['pointerup','pointercancel','lostpointercapture','blur']) input.addEventListener(name, () => { model.end(); sync(); });
    input.addEventListener('input', () => {
      flashId = null;
      if (input === angleControl) model.setAngle(input.valueAsNumber);
      else model.updateGroup(model.selected,{[input.id]:input.valueAsNumber});
      sync();
    });
  }

  const dial = $('dial');
  function turnDial(event) {
    const box = dial.getBoundingClientRect();
    const x = (event.clientX - box.left) / box.width * 200 - 100;
    const y = (event.clientY - box.top) / box.height * 140 - 96;
    if (Math.hypot(x,y)<6) return;
    const theta = Math.atan2(x,-y) * 180 / Math.PI;
    model.setAngle(Math.round((Math.max(-110,Math.min(110,theta))+110)*180/220));
    sync();
  }
  dial.addEventListener('pointerdown', event => {
    if (event.button !== 0 || !event.isPrimary) return;
    dial.setPointerCapture(event.pointerId);
    model.begin();
    turnDial(event);
  });
  dial.addEventListener('pointermove', event => {if (dial.hasPointerCapture(event.pointerId)) turnDial(event);});
  dial.addEventListener('lostpointercapture', () => { model.end(); sync(); });

  $('group').addEventListener('change', () => { model.selectGroup($('group').value); flash(model.selected); sync(); });
  $('add-strip').addEventListener('click', () => { model.addStrip(); flash(model.selected); sync(); });
  $('remove-strip').addEventListener('click', () => { model.removeStrip(); flashId=null; sync(); });
  $('undo').addEventListener('click', () => { model.undo(); flashId=null; sync(); });
  $('reset').addEventListener('click', () => { model.reset(); flashId=null; sync(); notify('已复原当前标本'); });
  const help = $('principles');
  $('help').addEventListener('click', () => help.showModal());
  $('close-help').addEventListener('click', () => help.close());
  help.addEventListener('click', event => {
    if (event.target !== help) return;
    const r = help.getBoundingClientRect();
    if (event.clientX<r.left || event.clientX>r.right || event.clientY<r.top || event.clientY>r.bottom) help.close();
  });

  function enlarge(open) {
    $('view').classList.toggle('enlarged',open);
    document.body.style.overflow = open ? 'hidden' : '';
    const label = open ? '收起视场' : '放大视场';
    $('expand-view').title = label;
    $('expand-view').setAttribute('aria-label',label);
    $('expand-view').setAttribute('aria-expanded', String(open));
    for (const el of [document.querySelector('.topbar'),document.querySelector('.intro'),document.querySelector('.controls'),document.querySelector('.library')]) el.inert = open;
    schedule();
  }
  $('expand-view').addEventListener('click', () => enlarge(!$('view').classList.contains('enlarged')));
  document.addEventListener('keydown',event => {
    if (event.key === 'Escape' && $('view').classList.contains('enlarged')) enlarge(false);
  });

  $('export').addEventListener('click', async () => {
    const button = $('export');
    const groups = model.groups, scene = model.scene, angle = model.angle;
    button.disabled = true;
    notify('正在生成 2400 × 1440 图版…');
    try {
      await new Promise(resolve => setTimeout(resolve,30));
      const out = document.createElement('canvas');
      PolarRender.paint(out, PolarRender.prepare(groups,2400,1440),angle);
      const blob = await new Promise(resolve => out.toBlob(resolve,'image/png'));
      if (!blob) throw new Error('PNG encoding unavailable');
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = 'polar-room-' + scene.id + '-' + angle + 'deg.png';
      document.body.append(a);
      a.click();
      a.remove();
      setTimeout(() => URL.revokeObjectURL(url),60000);
      notify('PNG 图版已生成');
    } catch {
      notify('图版生成失败，请再试一次');
    } finally {
      button.disabled = false;
    }
  });
  window.addEventListener('pagehide', () => model.end());
  new ResizeObserver(schedule).observe($('field-wrap'));
  buildDial();
  buildCards();
  sync();
})();
