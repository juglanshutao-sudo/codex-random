'use strict';
const q = id => document.getElementById(id);
const SAMPLE = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="-12 -8 240 140">
  <rect x="-12" y="-8" width="240" height="140" fill="#193f3c"/>
  <path d="M-12 102 Q40 51 90 86 T228 65 V132 H-12Z" fill="#326e62"/>
  <path d="M-12 112 Q32 76 82 98 T228 85 V132 H-12Z" fill="#7ba083"/>
  <circle cx="157" cy="39" r="22" fill="#e8a965"/>
  <path d="M-12 104 Q68 22 126 101 T228 97" fill="none" stroke="#f3d3a3" stroke-width="2"/>
  <svg x="10" y="8" width="78" height="56" viewBox="0 0 120 52" preserveAspectRatio="xMaxYMid slice">
    <rect width="120" height="52" fill="#e9dcb6"/>
    <path d="M0 52 L35 16 L54 38 L79 6 L120 52Z" fill="#ab4f30"/>
    <circle cx="89" cy="15" r="9" fill="#f8be72"/>
  </svg>
  <path d="M211 106 h10 m-5 -5 v10 M-5 5 h10 m-5 -5 v10" stroke="#f3d3a3"/>
</svg>`;
let lastReport;
let importGeneration = 0;

function element(tag, text, cls) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (cls) node.className = cls;
  return node;
}

function sizes(value) {
  const parts = value.split(/[，,\n]+/).map(part => part.trim()).filter(Boolean);
  if (!parts.length || parts.length > 6) throw new Error('请指定 1–6 个视口。');
  return parts.map(part => {
    const match = /^(\d+)\s*[xX×]\s*(\d+)$/.exec(part);
    if (!match || match.slice(1).some(v => +v < 16 || +v > 4096)) throw new Error('每组尺寸须在 16–4096 px，格式如 320×160。');
    return match.slice(1).map(Number);
  });
}

function compose(parent, child, x, y) {
  const [px,py,tx,ty] = parent;
  const [sx,sy,a,b] = child;
  return [px*sx,py*sy,tx+px*(x+a),ty+py*(y+b)];
}

function matrixEntries(matrix) {
  return [matrix.a,matrix.d,matrix.e,matrix.f];
}

function evaluate(source, width, height, override) {
  const parsed = safeSVG(source);
  const root = parsed.element;
  root.setAttribute('width',width);
  root.setAttribute('height',height);
  if (override) root.setAttribute('preserveAspectRatio',override);
  const holder = element('div',undefined,'measure');
  holder.setAttribute('aria-hidden','true');
  holder.append(root);
  document.body.append(holder);
  try {
    const screen = holder.getBoundingClientRect();
    const rows = [];
    for (const scope of parsed.scopes) {
      const local = scope.parent ? scope.geometry : [0,0,width,height];
      const [x,y,w,h] = local;
      const result = fit(scope.box,w,h,scope.parent ? scope.rawAspect : (override || scope.rawAspect));
      const parent = scope.parent ? rows[scope.parent.index] : null;
      const expected = parent ? compose(parent.matrix,result.matrix,x,y) : result.matrix;
      const rootViewport = parent ? [
        parent.matrix[0]*x+parent.matrix[2], parent.matrix[1]*y+parent.matrix[3],
        parent.matrix[0]*w, parent.matrix[1]*h
      ] : local;
      const visibility = scopedVisibility(rootViewport,expected,scope.box,parent?.effectiveViewport);
      const ctm = scope.element.getScreenCTM();
      const measured = matrixEntries(ctm);
      measured[2] -= screen.left;
      measured[3] -= screen.top;
      const maxRelativeError = Math.max(...expected.map((n,i) => Math.abs(n-measured[i])/Math.max(1,Math.abs(n))));
      rows.push({scope:scope.index, parent:scope.parent?.index ?? null, viewBox:scope.box,
        preserveAspectRatio:(scope.parent ? scope.rawAspect : (override || scope.rawAspect)) ?? 'xMidYMid meet',
        viewport:local, rootViewport, ...visibility, ...result, localMatrix:result.matrix, matrix:expected, chromiumMatrix:measured, maxRelativeError});
    }
    return { root, rows, skipped:parsed.skipped };
  } finally {
    holder.remove();
  }
}

function plate(root,width,height,rows) {
  const result = rows[0];
  const figure = element('figure',undefined,'plate');
  const frame = element('div',undefined,'frame');
  const viewport = element('div',undefined,'preview');
  viewport.style.aspectRatio = `${width}/${height}`;
  viewport.style.width = `min(100%, ${170*width/height}px)`;
  root.setAttribute('width','100%');
  root.setAttribute('height','100%');
  root.style.display = 'block';
  viewport.append(root);
  for (const scope of rows.slice(1)) {
    if (!scope.effectiveViewport) continue;
    const [x,y,w,h] = scope.effectiveViewport;
    const marker = element('span',String(scope.scope),'scope-marker');
    marker.classList.toggle('scope-clipped',scope.ancestorClipped);
    marker.style.left = `${x/width*100}%`;
    marker.style.top = `${y/height*100}%`;
    marker.style.width = `${w/width*100}%`;
    marker.style.height = `${h/height*100}%`;
    marker.setAttribute('aria-hidden','true');
    viewport.append(marker);
  }
  frame.append(viewport);
  const active = amount => amount.some(v => v > 1e-7);
  const label = active(result.crop) ? '裁切' : active(result.padding) ? '留白' :
    Math.abs(result.matrix[0]-result.matrix[1]) > 1e-7 ? '拉伸' : '等比填满';
  figure.append(frame,element('figcaption',`${width} × ${height} · ${label}`));
  return figure;
}

const format = value => value.map(n => +n.toPrecision(5)).join(' / ');
function details(reports) {
  const table = element('table');
  table.setAttribute('role','table');
  const head = element('thead');
  head.setAttribute('role','rowgroup');
  const tr = element('tr');
  tr.setAttribute('role','row');
  const labels = ['画幅 / 节点','根坐标矩阵 sx / sy / tx / ty','留白 L/T/R/B','裁切 L/T/R/B','浏览器差异','可见源区域 X/Y/W/H'];
  for (const name of labels) {
    const th = element('th',name);
    th.scope = 'col';
    th.setAttribute('role','columnheader');
    tr.append(th);
  }
  head.append(tr); table.append(head);
  const body = element('tbody');
  body.setAttribute('role','rowgroup');
  for (const report of reports) for (const row of report.scopes) {
    const tr = element('tr');
    tr.setAttribute('role','row');
    const values = [
      `${report.width}×${report.height} / ${row.scope === 0 ? '根' : '#'+row.scope}`,
      format(row.matrix),format(row.padding),format(row.crop),row.maxRelativeError.toExponential(1),
      (row.visibleSource ? format(row.visibleSource) : '无') + (row.ancestorClipped ? ' · 父级裁切' : '')
    ];
    values.forEach((value,index) => {
      const cell = element('td',value);
      cell.dataset.label = index === 1 ? '根坐标矩阵' : index === 5 ? '可见源区域' : labels[index];
      cell.setAttribute('role','cell');
      tr.append(cell);
    });
    body.append(tr);
  }
  table.append(body);
  return [table,element('p','留白按父级视口单位计算，裁切按当前 viewBox 单位计算。矩阵换算到根视口像素。可见源区域取当前 viewBox、视口和所有祖先视口的交集。实际图元可包含额外空隙。','note')];
}

function invalidate() {
  lastReport = null;
  q('download').disabled = true;
  q('message').removeAttribute('data-error');
  q('message').textContent = '设置有改动。生成校样后可导出最新报告。';
}

function audit() {
  const message = q('message');
  message.removeAttribute('data-error');
  try {
    const reports = [];
    const plates = [];
    const skipped = new Set();
    for (const [width,height] of sizes(q('sizes').value)) {
      const result = evaluate(q('source').value,width,height,q('mode').value);
      result.skipped.forEach(item => skipped.add(item));
      reports.push({width,height,scopes:result.rows});
      plates.push(plate(result.root,width,height,result.rows));
    }
    lastReport = {schema_version:2, browser:navigator.userAgent, edgeOrder:['left','top','right','bottom'],
      coordinateConvention:'[scaleX, scaleY, translateX, translateY]', omitted:[...skipped], viewports:reports};
    q('plates').replaceChildren(...plates);
    q('table').replaceChildren(...details(reports));
    q('download').disabled = false;
    const mismatch = reports.some(report => report.scopes.some(row => row.maxRelativeError > 1e-4));
    message.textContent = (mismatch ? '检测到测量差异。' : '浏览器矩阵对照通过。') +
      (skipped.size ? ' 校样忽略：'+[...skipped].join('、')+'。' : '');
  } catch(error) {
    lastReport = null;
    q('download').disabled = true;
    q('plates').replaceChildren();
    q('table').replaceChildren();
    message.setAttribute('data-error','');
    message.textContent = error.message;
  }
}

for (const id of ['source','sizes']) q(id).addEventListener('input',() => {
  importGeneration++;
  invalidate();
});
q('audit').addEventListener('click',audit);
q('mode').addEventListener('change',audit);
q('reset').addEventListener('click',() => {
  importGeneration++;
  q('source').value = SAMPLE;
  q('sizes').value = '320×160, 210×210, 135×270';
  q('mode').value = '';
  q('file').value = '';
  audit();
});
q('file').addEventListener('change',async event => {
  const file = event.target.files[0];
  if (!file) return;
  const generation = ++importGeneration;
  invalidate();
  if (file.size > 800000) {
    q('message').textContent = '文件上限为 800,000 字节。';
    q('message').setAttribute('data-error','');
    return;
  }
  try {
    const source = await file.text();
    if (generation !== importGeneration) return;
    q('source').value = source;
    audit();
  } catch {
    if (generation !== importGeneration) return;
    q('message').textContent = '读取文件失败。';
    q('message').setAttribute('data-error','');
  }
});
q('download').addEventListener('click',() => {
  if (!lastReport) return;
  const url = URL.createObjectURL(new Blob([JSON.stringify(lastReport,null,2)+'\n'],{type:'application/json'}));
  const link = element('a');
  link.href = url;
  link.download = 'svg-viewport-audit.json';
  link.click();
  setTimeout(() => URL.revokeObjectURL(url),2000);
});
q('source').value = SAMPLE;
audit();
