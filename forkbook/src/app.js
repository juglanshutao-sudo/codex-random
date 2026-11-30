(() => {
  'use strict';
  const $ = id => document.getElementById(id);
  const { fresh, parse, sheet } = FoldModel;
  const storageKey = 'forkbook.draft.v1';
  let book = fresh();
  let index = 0;
  let spread = false;
  let pendingImport = null;
  let noticeTimer;
  let readerMode = true;
  let reader;
  let branchEditor;
  let lastStored = null;
  let storageConflict = false;
  const icons = {
    routes:'<circle cx="5" cy="12" r="2.5"/><circle cx="19" cy="5" r="2.5"/><circle cx="19" cy="19" r="2.5"/><path d="M8 12h3l5-6m-5 6 5 6"/>',
    guide:'<path d="m3 5 6-2 6 2 6-2v15l-6 3-6-3-6 3zM9 3v15m6-13v16"/>',
    printer:'<path d="M6 8V3h12v5M6 17H3V9h18v8h-3M6 14h12v7H6z"/><path d="M17 11h1"/>',
    book:'<path d="M3 4c3-1 6 0 9 2 3-2 6-3 9-2v14c-3-1-6 0-9 2-3-2-6-3-9-2zM12 6v14"/>',
    grid:'<rect x="3" y="5" width="18" height="14" rx="1"/><path d="M3 12h18M9 5v14m6-14v14"/>',
    save:'<path d="M19 11v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h10m-7 8 3 3 9-10"/>',
    left:'<path d="m15 5-7 7 7 7"/>', right:'<path d="m9 5 7 7-7 7"/>',
    upload:'<path d="M12 15V3m-5 5 5-5 5 5M4 15v5h16v-5"/>',
    download:'<path d="M12 3v12m-5-5 5 5 5-5M4 16v4h16v-4"/>',
    close:'<path d="m6 6 12 12M18 6 6 18"/>'
  };
  for (const icon of document.querySelectorAll('i[data-icon]')) {
    icon.setAttribute('aria-hidden','true');
    icon.innerHTML = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">' + icons[icon.dataset.icon] + '</svg>';
  }

  const pad = n => String(n).padStart(2,'0');
  const kind = i => i === 0 ? '封面' : i === 7 ? '封底' : '内页';
  const make = (tag, cls) => {
    const el = document.createElement(tag);
    if (cls) el.className = cls;
    return el;
  };
  function notify(text) {
    $('message').textContent = text;
    $('message').hidden = false;
    clearTimeout(noticeTimer);
    noticeTimer = setTimeout(() => { $('message').hidden = true; }, 5400);
  }
  function persist() {
    try {
      const current = localStorage.getItem(storageKey);
      if (storageConflict || current !== lastStored) {
        storageConflict = true;
        $('saveText').textContent = '另一窗口已修改，请先导出此稿再刷新';
        notify('另一窗口已有新稿。请先导出本页草稿，再刷新以载入新稿。');
        return;
      }
      const serialized = JSON.stringify(book);
      localStorage.setItem(storageKey, serialized);
      lastStored = serialized;
      $('saveText').textContent = '更改已保存在此浏览器';
    } catch {
      $('saveText').textContent = '浏览器无法保存，请导出草稿';
    }
  }
  try {
    const saved = localStorage.getItem(storageKey);
    lastStored = saved;
    if (saved !== null) {
      try {
        book = parse(saved);
        $('saveText').textContent = '已恢复上次的草稿';
      } catch {
        $('saveText').textContent = '存档读取失败，已打开样刊';
      }
    }
  } catch {
    $('saveText').textContent = '浏览器无法保存，请导出草稿';
  }

  function makeSheet(interactive) {
    const grid = make('div','sheet-grid');
    sheet.forEach((row, r) => row.forEach(n => {
      const cell = make(interactive ? 'button' : 'div','sheet-cell' + (r === 0 ? ' rotated' : ''));
      if (interactive) {
        cell.type = 'button';
        cell.setAttribute('aria-label','编辑第 ' + n + ' 页');
        cell.addEventListener('click', () => { selectPage(n - 1); $('titleInput').focus({preventScroll:true}); });
      }
      cell.append(FoldPage.render(book.pages[n - 1], n - 1));
      grid.append(cell);
    }));
    const lines = document.createElementNS('http://www.w3.org/2000/svg','svg');
    lines.setAttribute('viewBox','0 0 297 210');
    lines.setAttribute('class','fold-lines');
    lines.setAttribute('aria-hidden','true');
    lines.innerHTML = '<path d="M74.25 0v210M148.5 0v210M222.75 0v210M0 105h74.25m148.5 0H297" stroke="#626857" stroke-width=".24" stroke-dasharray="1.8 1.45" fill="none"/><path d="M74.25 105h148.5m-148.5-2v4m148.5-4v4" class="cut-line" stroke="#a23c29" stroke-width=".48" fill="none"/>';
    grid.append(lines);
    return grid;
  }
  function drawThumbnail(i) {
    const btn = $('thumbs').children[i];
    const page = book.pages[i];
    btn.querySelector('.thumb-paper').replaceChildren(FoldPage.render(page,i));
    btn.querySelector('.thumb-title').textContent = page.title || kind(i);
    btn.setAttribute('aria-label','第 ' + (i+1) + ' 页，' + kind(i) + '，' + (page.title || '无标题'));
  }
  function buildThumbnails() {
    $('thumbs').replaceChildren();
    book.pages.forEach((page, i) => {
      const btn = make('button','thumb');
      btn.type = 'button';
      btn.innerHTML = '<span class="thumb-plate" aria-hidden="true"><span class="thumb-no"></span><span class="thumb-paper"></span></span><span class="thumb-title"></span>';
      btn.querySelector('.thumb-no').textContent = pad(i+1);
      btn.addEventListener('click', () => {
        selectPage(i);
        if (window.matchMedia('(max-width:660px)').matches) $('pageView').scrollIntoView({block:'start'});
      });
      btn.addEventListener('keydown', e => {
        const target = {ArrowLeft:Math.max(0,i-1), ArrowRight:Math.min(7,i+1), Home:0, End:7}[e.key];
        if (target !== undefined) {
          e.preventDefault();
          selectPage(target);
          $('thumbs').children[target].focus();
        }
      });
      $('thumbs').append(btn);
      drawThumbnail(i);
    });
  }

  function updateFace() {
    const page = book.pages[index];
    $('pageFace').replaceChildren(FoldPage.render(page,index));
    $('titleCount').textContent = page.title.length + ' / 16';
    $('bodyCount').textContent = page.body.length + ' / 72';
    if (spread) $('sheetHolder').replaceChildren(makeSheet(true));
  }
  function updateChoices() {
    for (const [holder,key] of [['artChoices','art'],['toneChoices','tone']]) {
      for (const btn of $(holder).children) btn.setAttribute('aria-pressed', String(btn.dataset.value === book.pages[index][key]));
    }
  }
  function change(key,value) {
    if (book.pages[index][key] === value) return;
    book.pages[index][key] = value;
    updateFace();
    drawThumbnail(index);
    updateChoices();
    renderMap();
    persist();
  }
  function renderMap() {
    if (readerMode) return;
    ForkMap.render($('routeMap'),book.pages,index,i => {
      selectPage(i);
      const first = $('branchBox').querySelector('input, [data-branch-add]:enabled');
      first?.focus({preventScroll:true});
    });
  }
  function setPanels(reading) {
    readerMode = reading;
    $('reader').hidden = !reading;
    $('inspector').hidden = reading;
    $('sequence').hidden = reading;
    $('routeTools').hidden = reading;
    $('readBtn').setAttribute('aria-pressed',String(reading));
    document.querySelector('.desk').classList.toggle('reading',reading);
  }
  function showReaderPage(i) {
    index = i;
    spread = false;
    setPanels(true);
    $('singleBtn').setAttribute('aria-pressed','false');
    $('sheetBtn').setAttribute('aria-pressed','false');
    $('sheetView').hidden = true;
    $('pager').hidden = true;
    $('pageView').hidden = false;
    $('stageState').textContent = '故事试读';
    $('stock').textContent = '第 ' + pad(i+1) + ' 页 / 08';
    $('pageFace').replaceChildren(FoldPage.render(book.pages[i],i));
  }
  function setView(isSheet) {
    setPanels(false);
    spread = isSheet;
    $('pageView').hidden = isSheet;
    $('pager').hidden = isSheet;
    $('sheetView').hidden = !isSheet;
    $('singleBtn').setAttribute('aria-pressed', String(!isSheet));
    $('sheetBtn').setAttribute('aria-pressed', String(isSheet));
    $('stock').textContent = isSheet ? '297 × 210 mm' : 'A4 八分之一';
    $('stageState').textContent = isSheet ? 'A4 单面拼版' : kind(index) + '预览';
    if (isSheet) $('sheetHolder').replaceChildren(makeSheet(true));
  }
  function selectPage(i) {
    index = i;
    const page = book.pages[i];
    $('editorTitle').textContent = '编辑' + kind(i);
    $('currentNo').textContent = 'P. ' + pad(i+1);
    $('pageIndicator').textContent = pad(i+1) + ' / 08';
    $('prev').disabled = i === 0;
    $('next').disabled = i === 7;
    $('titleInput').value = page.title;
    $('bodyInput').value = page.body;
    Array.from($('thumbs').children).forEach((btn,j) => {
      if (j === i) btn.setAttribute('aria-current','page');
      else btn.removeAttribute('aria-current');
    });
    setView(false);
    updateFace();
    updateChoices();
    branchEditor?.refresh();
    renderMap();
  }
  function addChoice(holder, key, id, label, swatchColor) {
    const btn = make('button');
    btn.type = 'button';
    btn.title = label;
    btn.setAttribute('aria-label',label);
    btn.dataset.value = id;
    if (swatchColor) {
      const chip = make('span','swatch');
      chip.style.background = swatchColor;
      btn.append(chip,document.createTextNode(label));
    } else if (id === 'none') {
      btn.append(make('span','no-art'));
    } else {
      btn.innerHTML = FoldArt.draw(id);
    }
    btn.addEventListener('click',() => change(key,id));
    $(holder).append(btn);
  }
  FoldArt.options.forEach(({id,label}) => addChoice('artChoices','art',id,label));
  for (const [id,label,color] of [['paper','米白','#f4efd9'],['sage','鼠尾草','#d6dfca'],['rose','陶粉','#f0cfc0']]) addChoice('toneChoices','tone',id,label,color);

  $('titleInput').addEventListener('input',e => change('title',e.target.value));
  $('bodyInput').addEventListener('input',e => {
    let value = e.target.value;
    const lines = value.split('\n');
    if (lines.length > 4) {
      value = lines.slice(0,3).concat(lines.slice(3).join(' ')).join('\n');
      e.target.value = value;
      notify('正文最多四行，多出的换行已改为空格。');
    }
    change('body',value);
  });
  $('prev').addEventListener('click', () => { if (index > 0) selectPage(index-1); });
  $('next').addEventListener('click', () => { if (index < 7) selectPage(index+1); });
  $('readBtn').addEventListener('click',() => reader.resume());
  $('singleBtn').addEventListener('click',() => selectPage(index));
  $('sheetBtn').addEventListener('click',() => {
    if (readerMode) selectPage(index);
    setView(true);
  });
  const preparePrint = () => $('printSheet').replaceChildren(makeSheet(false));
  window.addEventListener('beforeprint',preparePrint);
  $('printBtn').addEventListener('click', () => { preparePrint(); window.print(); });
  $('guideBody').append(FoldGuide.render());
  $('guideBtn').addEventListener('click',() => $('guideDialog').showModal());
  document.querySelectorAll('dialog .close').forEach(btn => btn.addEventListener('click',() => btn.closest('dialog').close()));
  $('exportBtn').addEventListener('click',() => {
    const file = new Blob([JSON.stringify(book,null,2)],{type:'application/json;charset=utf-8'});
    const url = URL.createObjectURL(file);
    const link = make('a');
    link.href = url;
    link.download = (book.pages[0].title || '岔页').replace(/[\\/:*?"<>|]/g,'_') + '.forkbook.json';
    document.body.append(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url),1500);
  });
  $('loadBtn').addEventListener('click',() => $('fileInput').click());
  $('fileInput').addEventListener('change',async e => {
    const file = e.target.files[0];
    e.target.value = '';
    if (!file) return;
    try {
      if (file.size > 128 * 1024) throw new Error('文件太大，请选择岔页导出的 JSON 草稿。');
      pendingImport = parse(await file.text());
      $('importDescription').textContent = '将用《' + (pendingImport.pages[0].title || '无标题') + '》的八页内容替换当前草稿。';
      $('importDialog').showModal();
    } catch (error) {
      pendingImport = null;
      notify('导入失败。' + error.message);
    }
  });
  $('importDialog').addEventListener('close',() => { pendingImport = null; });
  $('cancelLoad').addEventListener('click',() => $('importDialog').close());
  $('confirmLoad').addEventListener('click',() => {
    if (!pendingImport) return;
    book = pendingImport;
    pendingImport = null;
    buildThumbnails();
    reader.start();
    selectPage(0);
    persist();
    $('importDialog').close();
    notify('已打开八页草稿。');
  });
  buildThumbnails();
  branchEditor = BranchEditor.mount($('branchBox'), {
    getBook:() => book, getIndex:() => index,
    change:choices => change('choices',choices)
  });
  reader = StoryReader.mount($('reader'), {getBook:() => book,showPage:showReaderPage});
  reader.start();
  preparePrint();
})();
