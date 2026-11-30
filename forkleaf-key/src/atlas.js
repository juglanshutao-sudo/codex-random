/* The cabinet and the exported key use the same decision-tree transcription. */
(() => {
  'use strict';

  function element(doc, tag, className, content) {
    const node = doc.createElement(tag);
    if (className) node.className = className;
    if (content !== undefined) node.textContent = content;
    return node;
  }

  function action(text, id, listener, primary = false) {
    const button = element(document, 'button', 'atlas-button' + (primary ? ' atlas-primary' : ''), text);
    button.type = 'button';
    if (id) button.id = id;
    button.addEventListener('click', listener);
    return button;
  }

  function frame(id, titleId, title, description) {
    const dialog = document.getElementById(id);
    const header = element(document, 'header', 'atlas-header');
    const heading = element(document, 'h2', '', title);
    heading.id = titleId;
    const close = action('×', '', () => dialog.close());
    close.className = 'atlas-close';
    close.setAttribute('aria-label', '关闭' + title);
    const intro = element(document, 'p', 'atlas-intro', description);
    header.append(heading, close, intro);
    const body = element(document, 'div', 'atlas-body');
    const footer = element(document, 'footer', 'atlas-footer');
    dialog.replaceChildren(header, body, footer);
    return { dialog, body, footer };
  }

  function show(dialog) {
    if (!dialog.open) dialog.showModal();
  }

  const pad = number => String(number).padStart(2, '0');

  function stepsFrom(root) {
    const steps = [];
    const numbers = new Map();
    function visit(node) {
      if (node.trait == null || numbers.has(node)) return;
      numbers.set(node, steps.length + 1);
      steps.push(node);
      visit(node.yes);
      visit(node.no);
    }
    visit(root);
    return { steps, numbers };
  }

  function leaf(doc, indices) {
    const group = element(doc, 'div', 'atlas-leaf');
    const label = indices.length > 1 ? '这些标本在当前矩阵中具有相同的性状' : '标本';
    group.append(element(doc, 'small', '', label));
    const names = element(doc, 'ul');
    for (const index of indices) {
      names.append(element(doc, 'li', '', window.ForkData.specimens[index].name));
    }
    group.append(names);
    return group;
  }

  function renderKey(doc, root, prefix, interactive) {
    const list = element(doc, 'div', 'atlas-key');
    if (root.trait == null) {
      list.append(leaf(doc, root.indices));
      return list;
    }
    const { steps, numbers } = stepsFrom(root);
    for (const node of steps) {
      const card = element(doc, 'section', 'atlas-step');
      card.id = prefix + numbers.get(node);
      card.tabIndex = -1;
      const heading = element(doc, 'h3', 'atlas-step-title');
      heading.append(element(doc, 'span', 'atlas-number', pad(numbers.get(node))),
        doc.createTextNode(window.ForkData.traits[node.trait].label));
      const options = element(doc, 'div', 'atlas-options');
      for (const [branch, answer] of [['yes', '有'], ['no', '无']]) {
        const child = node[branch];
        const option = element(doc, 'div', 'atlas-option');
        option.append(element(doc, 'span', 'atlas-answer atlas-' + branch, answer));
        if (child.trait == null) {
          option.append(leaf(doc, child.indices));
        } else {
          const step = numbers.get(child);
          const link = element(doc, 'a', 'atlas-jump', '转至第 ' + pad(step) + ' 问');
          link.href = '#' + prefix + step;
          if (interactive) link.addEventListener('click', event => {
            event.preventDefault();
            const target = doc.getElementById(prefix + step);
            target.focus({ preventScroll: true });
            target.scrollIntoView({ block: 'nearest' });
          });
          option.append(link);
        }
        options.append(option);
      }
      card.append(heading, options);
      list.append(card);
    }
    return list;
  }

  function matrixTable(doc, matrix, editable) {
    const { traits, specimens } = window.ForkData;
    const table = element(doc, 'table', 'atlas-table');
    const caption = element(doc, 'caption', '', editable ? '标本性状编辑表' : '标本性状核对表');
    table.append(caption);
    const head = table.createTHead().insertRow();
    const corner = element(doc, 'th', '', '标本');
    corner.scope = 'col';
    head.append(corner);
    for (const trait of traits) {
      const th = element(doc, 'th', '', trait.label);
      th.scope = 'col';
      if (trait.detail) th.title = trait.detail;
      head.append(th);
    }
    const body = table.createTBody();
    specimens.forEach((specimen, row) => {
      const tr = body.insertRow();
      const name = element(doc, 'th', '', specimen.name);
      name.scope = 'row';
      tr.append(name);
      traits.forEach((trait, column) => {
        const td = tr.insertCell();
        if (editable) {
          const label = element(doc, 'label', 'atlas-check');
          const check = element(doc, 'input');
          check.type = 'checkbox';
          check.checked = !!matrix[row][column];
          check.dataset.row = String(row);
          check.dataset.trait = String(column);
          check.setAttribute('aria-label', specimen.name + ' · ' + trait.label);
          check.addEventListener('change', () => { matrix[row][column] = Number(check.checked); });
          label.append(check);
          td.append(label);
        } else {
          td.textContent = matrix[row][column] ? '1' : '0';
        }
      });
    });
    return table;
  }

  const printStyles = `
    :root {color-scheme:light}
    *{box-sizing:border-box} body{margin:0 auto;max-width:60rem;padding:3rem 1.5rem;color:#222c24;background:white;font:16px/1.55 system-ui,"Microsoft YaHei",sans-serif}
    h1,h2,h3,.atlas-leaf li{font-family:"Noto Serif CJK SC","Songti SC",serif}
    h1{font-size:2.6rem;margin:0 0 .4rem}h2{font-size:1.65rem;border-bottom:2px solid;padding-bottom:.35rem;margin:2rem 0 .7rem}
    h3{margin:0 0 .6rem;font-size:1.2rem}.atlas-step{break-inside:avoid;padding:.8rem 0;border-bottom:1px solid #b7bbb5}
    .atlas-number{display:inline-block;margin-right:.8rem;font:600 1rem monospace}
    .atlas-options{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:1rem}
    .atlas-option{display:flex;gap:.65rem;align-items:baseline}.atlas-answer{font-weight:700}.atlas-answer::after{content:" ·"}
    .atlas-leaf small{display:block}.atlas-leaf ul{margin:0;padding:0;list-style:none}.atlas-leaf li{font-weight:bold}
    a{color:inherit;text-underline-offset:.2em}dt{font-weight:bold}dd{margin:0 0 .65rem}
    .atlas-matrix-scroll{overflow-x:auto}table{width:100%;font-size:.87rem;border-collapse:collapse}th,td{border:1px solid #a4aaa3;padding:.35rem;text-align:center}th:first-child{white-space:nowrap}
    caption{text-align:left;font-weight:600;margin:.45rem 0}p{margin:.3rem 0 1rem}
    @media(max-width:34rem){body{padding:1rem}.atlas-options{grid-template-columns:1fr;gap:.55rem}}
    @page{margin:13mm}@media print{.atlas-reference{break-before:page}body{padding:0;color:#111;font-size:10pt;max-width:none}h1{font-size:22pt}h2{font-size:15pt;break-after:avoid}h3{font-size:12pt}a{text-decoration:none}.atlas-options{grid-template-columns:1fr 1fr}.atlas-matrix-scroll{overflow:visible}.atlas-table{font-size:8pt;table-layout:fixed}.atlas-table th{white-space:normal;overflow-wrap:anywhere}th,td{padding:2pt}tr{break-inside:avoid}thead{display:table-header-group}}
  `;

  function exportKey(matrix, root) {
    const { traits, specimens } = window.ForkData;
    const doc = document.implementation.createHTMLDocument('植物检索表');
    doc.documentElement.lang = 'zh-CN';
    const charset = element(doc, 'meta');
    charset.setAttribute('charset', 'utf-8');
    const viewport = element(doc, 'meta');
    viewport.name = 'viewport';
    viewport.content = 'width=device-width,initial-scale=1';
    doc.head.prepend(charset, viewport);
    doc.head.append(element(doc, 'style', '', printStyles));
    const body = doc.body;
    body.append(element(doc, 'h1', '', '植物检索表'),
      element(doc, 'p', '', specimens.length + ' 份标本 · ' + traits.length + ' 项性状'),
      element(doc, 'h2', '', '二歧检索'),
      element(doc, 'p', '', root.trait == null ? '当前矩阵下的检索结果如下。' : '从第 01 问开始。每问依据观察结果选择「有」或「无」，按编号查阅下一问，直到读到标本名。'),
      renderKey(doc, root, 'step-', false), element(doc, 'h2', stepsFrom(root).steps.length >= 6 ? 'atlas-reference' : '', '性状说明'));
    const descriptions = element(doc, 'dl');
    for (const trait of traits) {
      descriptions.append(element(doc, 'dt', '', trait.label), element(doc, 'dd', '', trait.detail || ''));
    }
    body.append(descriptions, element(doc, 'h2', '', '生成此表的特征记录'),
      element(doc, 'p', '', '1 表示具有该性状，0 表示不具有。矩阵记录了生成本检索表时各标本的取值。'));
    const scroll = element(doc, 'div', 'atlas-matrix-scroll');
    scroll.append(matrixTable(doc, matrix, false));
    body.append(scroll);
    const blob = new Blob(['<!doctype html>\n', doc.documentElement.outerHTML], { type: 'text/html;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const link = element(document, 'a');
    link.href = url;
    link.download = '植物检索表.html';
    document.getElementById('tree-dialog').append(link);
    link.click();
    link.remove();
    window.setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  function tree(matrix) {
    const rows = matrix.map(row => row.slice());
    const root = window.ForkSolver.analyze(rows);
    const { dialog, body, footer } = frame('tree-dialog', 'tree-title', '完整检索表',
      root.trait == null ? '现有性状将这些标本归为同一组。编辑矩阵可调整分类依据。' : '从第 01 问开始，按「有」或「无」沿分支查找标本。');
    body.append(renderKey(document, root, 'atlas-step-', true));
    footer.append(element(document, 'span', 'atlas-export-note', '离线 HTML · 支持打印'),
      action('导出检索表', 'export-key', () => exportKey(rows, root), true));
    show(dialog);
  }

  function matrix(input, onApply) {
    let draft = input.map(row => row.slice());
    const { dialog, body, footer } = frame('matrix-dialog', 'matrix-title', '编辑性状矩阵',
      '勾选表示图版具有该特征。应用后会重算检索表并换一张图版。改动仅在本次打开期间保留，可从检索树导出。');
    const scroll = element(document, 'div', 'atlas-matrix-scroll');
    scroll.tabIndex = 0;
    scroll.setAttribute('role', 'region');
    scroll.setAttribute('aria-label', '标本性状矩阵，可横向滚动');
    scroll.append(matrixTable(document, draft, true));
    const note = element(document, 'p', 'atlas-matrix-note', '每行是一份标本，每列是一项性状。可以左右滑动查看全部列。');
    note.setAttribute('role', 'status');
    body.append(scroll, note);
    footer.append(action('恢复默认', 'restore-matrix', () => {
      draft = window.ForkData.matrix.map(row => row.slice());
      scroll.replaceChildren(matrixTable(document, draft, true));
      note.textContent = '已载入默认矩阵，点击「应用矩阵」后生效。';
    }), action('取消', 'cancel-matrix', () => dialog.close()),
    action('应用矩阵', 'apply-matrix', () => {
      dialog.close();
      onApply(draft);
    }, true));
    show(dialog);
  }

  window.ForkAtlas = Object.freeze({ tree, matrix });
})();
