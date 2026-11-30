(() => {
  'use strict';

  const collection = [
    {
      name: '逐鹿双耳罐', english: 'Running Deer Amphora', code: '001', plate: 'I',
      image: './assets/deer.webp', material: '赤陶 · 黑彩', height: 34, difficulty: '入门',
      description: '鹿从一道回纹下跃出，前蹄正要落地。先认出口沿与双耳，再沿着鹿背的黑彩，把散开的罐腹接起来。',
      detail: ['绳索般的横纹绕过颈部，两只环耳接在肩上。', '鹿角向后舒展，背线和前蹄是辨认断口的好线索。', '足端微微外撇，细横纹沿着圈足闭合。'],
      finish: '鹿背的黑彩越过断口，重新连成了一笔。两只陶耳回到同一高度，罐肩的回纹也接成了圈。'
    },
    {
      name: '青釉莲瓣瓶', english: 'Celadon Lotus Vase', code: '002', plate: 'II',
      image: './assets/lotus.webp', material: '青瓷 · 刻花', height: 29, difficulty: '进阶',
      description: '细颈之下，两层莲瓣托住瓶腹。青釉在刻线里积得更深，沿一条叶脉向上，可以找到相邻的陶片。',
      detail: ['薄唇向外展开，细颈留着一圈浅刻线。', '透过青釉，能看到相叠的莲瓣和瓣内细脉。', '釉色在足端收住，露出一线深褐色的胎。'],
      finish: '上下两层莲瓣错落相接。沿瓶腹看过去，每一道叶脉都能从瓣根走到瓣尖。'
    },
    {
      name: '钴蓝游鱼罐', english: 'Cobalt Carp Jar', code: '003', plate: 'III',
      image: './assets/fish.webp', material: '白瓷 · 钴蓝彩', height: 26, difficulty: '挑战',
      description: '一尾蓝鱼逆着水草游动，鳞片沿圆腹渐渐收窄。先找鱼眼和尾鳍，再用肩部的卷草纹校准左右。',
      detail: ['短颈之下，卷草在罐肩连续铺开。', '鱼身中央的鳞片最大，靠近尾柄处逐排变细。', '几笔水草向上舒展，下方的莲瓣边饰环绕圈足。'],
      finish: '散落的鳞片回到了鱼身，尾鳍和水草的笔势也接续起来。整尾游鱼终于能从一道接缝游到下一道。'
    }
  ];
  const byId = id => document.getElementById(id);
  const text = (id, value) => { byId(id).textContent = value; };
  const show = (id, visible) => { byId(id).hidden = !visible; };
  const on = (id, listener) => byId(id).addEventListener('click', listener);
  const engine = window.SherdEngine;
  const images = new Map();
  const sessions = [];
  const storageKey = index => 'sherd-room:v1:vessel:' + index;
  let active = 0;
  let mode = 'archive';
  let dialogReturnTo = null;

  function readSession(index) {
    let stored;
    try {
      stored = JSON.parse(localStorage.getItem(storageKey(index)));
    } catch (error) {
      if (error.name !== 'SyntaxError') show('storage-warning', true);
    }
    const game = engine.createGame(index, stored?.game);
    const complete = engine.fittedCount(game) === game.pieces.length;
    return {game, started: complete || stored?.started === true, completed: complete || stored?.completed === true};
  }
  function save(index) {
    const {game, started, completed} = sessions[index];
    try {
      localStorage.setItem(storageKey(index), JSON.stringify({game:engine.serialize(game), started, completed}));
    } catch {
      show('storage-warning', true);
    }
  }
  const board = new window.SherdBoard(byId('board'), {
    onSelect: updateSelection,
    onChange(game) {
      if (mode !== 'game' || sessions[active].game !== game) return;
      const count = engine.fittedCount(game);
      if (count === game.pieces.length) {
        sessions[active].completed = true;
        save(active);
        renderRecord('complete');
        byId('next-artifact').focus({preventScroll:true});
      } else {
        save(active);
        updateProgress();
        if (!board.selectedId) board.cycle(1);
        updateSelection(board.selectedId);
      }
    },
    onAnnounce(message) { if (mode === 'game') text('feedback', message); }
  });
  function getImage(index) {
    if (!images.has(index)) {
      images.set(index, new Promise((resolve,reject) => {
        const image = new Image();
        image.onload = () => resolve(image);
        image.onerror = () => { images.delete(index); reject(new Error('图片读取失败')); };
        image.src = collection[index].image;
      }));
    }
    return images.get(index);
  }
  function drawShelf() {
    const items = byId('items');
    if (!items.children.length) {
      collection.forEach((item,index) => {
        const button = document.createElement('button');
        button.type = 'button';
        button.className = 'archive-item';
        button.innerHTML = '<img class="thumb" alt=""><span class="object-copy"><span class="object-no"></span><span class="object-name"></span><span class="object-name-en" lang="en"></span></span>';
        button.querySelector('img').src = item.image;
        button.querySelector('.object-name').textContent = item.name;
        button.querySelector('.object-name-en').textContent = item.english;
        button.addEventListener('click', () => {
          active = index;
          renderRecord('archive');
          if (matchMedia('(max-width:720px)').matches) byId('plate').scrollIntoView({block:'start'});
        });
        items.append(button);
      });
    }
    [...items.children].forEach((button,index) => {
      const item = collection[index];
      button.setAttribute('aria-pressed', String(index === active));
      const state = sessions[index].completed ? '已修复' : sessions[index].started ? '修复中' : '';
      button.querySelector('.object-no').textContent = 'SR / ' + item.code + (state ? ' · ' + state : '');
    });
    text('archive-total', '已修复 ' + sessions.filter(session => session.completed).length + ' / 3');
  }
  function updateScale() {
    if (mode === 'game') return;
    const height = byId('hero-image').clientHeight * 0.894;
    const cm = height / collection[active].height;
    const line = byId('scale-line');
    // Ten physical centimetres on the illustrated object's own scale.
    line.style.height = 10 * cm + 'px';
    line.style.setProperty('--cm', cm + 'px');
    line.innerHTML = '<i style="bottom:0">0</i><i style="bottom:50%">5</i><i style="bottom:100%">10</i>';
  }
  function updateSelection(id) {
    if (mode !== 'game') return;
    const piece = sessions[active].game.pieces.find(p => p.id === id && !p.locked);
    show('piece-preview', Boolean(piece));
    if (piece) board.drawPreview(byId('piece-preview'),piece.id);
    for (const target of ['turn-left','turn-right','hint','align','fit']) byId(target).disabled = !piece;
    text('piece-title', piece ? '陶片 ' + String(Number(piece.id.slice(1)) + 1).padStart(2,'0') : '选取一枚陶片');
  }
  function updateProgress() {
    const game = sessions[active].game;
    const count = engine.fittedCount(game);
    text('progress-count', count + ' / ' + game.pieces.length);
    byId('segments').replaceChildren(...game.pieces.map((_, index) => {
      const segment = document.createElement('i');
      if (index < count) segment.className = 'filled';
      return segment;
    }));
  }
  function renderRecord(view) {
    mode = view;
    const item = collection[active], session = sessions[active];
    const playing = mode === 'game';
    const count = session.game.pieces.length;
    byId('plate').classList.toggle('playing', playing);
    if (playing) byId('catalog-nav').removeAttribute('aria-current');
    else byId('catalog-nav').setAttribute('aria-current','page');
    for (const [id, visible] of Object.entries({'catalog-panel':mode==='archive','game-panel':playing,'complete-panel':mode==='complete','view-photo':!playing,'board':playing,'board-note':playing})) show(id, visible);
    text('record-title', item.name);
    text('latin', item.english);
    text('record-index', item.code + ' / 003');
    text('plate-label', playing ? '陶片拼合台' : '器物图版');
    text('plate-id', 'PL. ' + item.plate);
    text('record-kicker', playing ? '修复工作台' : mode === 'complete' ? '修复记录' : '修复档案');
    text('plate-foot', playing ? 'ASSEMBLY TABLE' : 'FRONT ELEVATION');
    text('plate-code', 'SR — ' + item.code);
    byId('hero-image').src = item.image;
    byId('hero-image').alt = item.name + '正面全形';
    text('description', item.description);
    text('material', item.material);
    text('height', item.height.toFixed(1) + ' cm');
    text('parts', count + ' 枚 · ' + item.difficulty);
    const fitted = engine.fittedCount(session.game);
    byId('start').querySelector('span').textContent = fitted === count ? '查看修复记录' : session.started ? '继续修复' : '开始修复';
    if (mode === 'complete') {
      text('completion-text', item.finish);
      show('export-status', false);
      text('next-artifact', sessions.every(s => s.completed) ? '返回器物档案' : '打开下一件档案');
    }
    drawShelf();
    requestAnimationFrame(updateScale);
  }
  let launchRequest = 0;
  async function enterGame() {
    const index = active, session = sessions[index], sequence = ++launchRequest;
    if (engine.fittedCount(session.game) === session.game.pieces.length) { renderRecord('complete'); return; }
    try {
      const image = await getImage(index);
      if (active !== index || launchRequest !== sequence || mode !== 'archive') return;
      session.started = true;
      save(index);
      renderRecord('game');
      updateProgress();
      board.load(image,session.game);
      board.setGuide(byId('guide').checked);
      board.cycle(1);
      text('feedback','把带标记的陶片拖向轮廓，再旋转至断口吻合。');
      byId('board').focus({preventScroll:true});
      if (matchMedia('(max-width:720px)').matches) byId('plate').scrollIntoView({block:'start'});
    } catch(error) {
      openDialog('<h2>图版未能载入</h2><p>请重新打开完整的离线文件，或确认源码目录中的三张器物图都在 assets 内。</p>');
      console.error(error);
    }
  }
  function openDialog(content) {
    const dialog = byId('dialog');
    if (!dialog.open) dialogReturnTo = document.activeElement;
    byId('dialog-body').innerHTML = content;
    const heading = byId('dialog-body').querySelector('h2');
    heading.id = 'dialog-title';
    dialog.setAttribute('aria-labelledby','dialog-title');
    if (!dialog.open) dialog.showModal();
  }
  function inspect() {
    const item = collection[active];
    openDialog('<h2>纹样观察</h2><div class="detail-crop"><img alt=""></div><div class="detail-tabs" aria-label="观察部位"></div><p class="inspect-caption"></p>');
    const image = document.querySelector('.detail-crop img');
    image.src = item.image;
    image.alt = item.name;
    const tabs = document.querySelector('.detail-tabs');
    const points = ['口沿','腹纹','圈足'];
    const select = index => {
      image.style.top = ['35%','-32%','-99%'][index];
      [...tabs.children].forEach((tab,i) => tab.setAttribute('aria-pressed',String(i === index)));
      document.querySelector('.inspect-caption').textContent = item.detail[index];
    };
    points.forEach((name,i) => {
      const button = document.createElement('button'); button.type = 'button'; button.textContent = name;
      button.addEventListener('click', () => select(i)); tabs.append(button);
    });
    select(1);
  }
  on('close-dialog', () => byId('dialog').close());
  byId('dialog').addEventListener('close', () => {
    if (dialogReturnTo?.isConnected && dialogReturnTo.getClientRects().length) dialogReturnTo.focus({preventScroll:true});
  });
  byId('dialog').addEventListener('click', event => {
    if (event.target === byId('dialog')) {
      const bounds = byId('dialog').getBoundingClientRect();
      if (event.clientX < bounds.left || event.clientX > bounds.right || event.clientY < bounds.top || event.clientY > bounds.bottom) byId('dialog').close();
    }
  });
  on('manual', () => openDialog('<h2>操作手册</h2><ol><li>从器物匣选一件，打开「观察纹样」，记住口沿、腹纹和圈足的模样。</li><li>开始修复后，器足已固定。点选陶片，拖到轮廓对应的位置，用 −15° 或 +15° 接上纹路。位置和角度吻合时，陶片会自行扣合。</li><li>「提示落点」会短暂标出所选陶片的位置。「辅助移至落点」适合小屏幕，角度仍由你校准。</li></ol><p class="keys"><b>键盘</b>　在拼合台上，用 N、P 选片，方向键移动，Shift 加方向键微调，Q、E 旋转，回车尝试拼合。</p><p class="keys">三件器物均为虚构的修复习作，尺寸为设计设定。进度保存在当前浏览器中。</p>'));
  function goHome() { launchRequest++; renderRecord('archive'); window.scrollTo(0,0); }
  on('home', goHome); on('catalog-nav', goHome); on('start', enterGame);
  on('inspect', inspect); on('reference', inspect);
  on('previous', () => board.cycle(-1)); on('next', () => board.cycle(1));
  on('turn-left', () => board.rotate(-15)); on('turn-right', () => board.rotate(15));
  on('hint', () => board.hint()); on('align', () => board.align()); on('fit', () => board.tryPlace());
  byId('guide').addEventListener('change', e => board.setGuide(e.target.checked));
  on('export-plate', async () => {
    const index = active;
    const button = byId('export-plate');
    button.disabled = true;
    try {
      await window.saveSherdPlate(collection[index], await getImage(index), sessions[index].game);
      if (mode === 'complete' && active === index) text('export-status','修复图版已生成，可在浏览器下载列表中查看。');
    } catch {
      if (mode === 'complete' && active === index) text('export-status','未能生成图版，请重试或换用支持 PNG 下载的浏览器。');
    } finally {
      button.disabled = false;
      if (mode === 'complete' && active === index) show('export-status',true);
    }
  });
  on('next-artifact', () => {
    for(let offset = 1; offset < collection.length; offset++) {
      const i = (active + offset) % collection.length;
      if (!sessions[i].completed) { active = i; break; }
    }
    goHome();
    byId('start').focus({preventScroll:true});
  });
  on('again', () => {
    openDialog('<h2>重新拼合这件器物？</h2><p>陶片将回到修复台上，器物匣会保留已修复记录。</p><div class="dialog-actions"><button type="button" id="cancel-replay">取消</button><button class="primary" type="button" id="confirm-replay">重新拼合</button></div>');
    on('cancel-replay', () => byId('dialog').close());
    on('confirm-replay', () => {
      byId('dialog').close(); sessions[active].game = engine.createGame(active); save(active); renderRecord('archive'); enterGame();
    });
  });
  for (let index = 0; index < collection.length; index++) sessions.push(readSession(index));
  byId('hero-image').addEventListener('load', updateScale);
  window.addEventListener('resize', updateScale);
  renderRecord('archive');
})();
