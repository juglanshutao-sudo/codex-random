(() => {
  'use strict';
  const $ = id => document.getElementById(id);
  const pad = n => String(n).padStart(2,'0');
  const same = (a,b) => JSON.stringify(a) === JSON.stringify(b);
  const placement = value => value === 1 ? '左' : value === -1 ? '右' : '·';
  const reading = value => value === 1 ? '左低' : value === -1 ? '右低' : '平';
  const toReading = char => ({'+':'左低','-':'右低','=':'平'})[char];
  const rowName = i => '第 '+(i+1)+' 行';
  const announce = message => { $('live').textContent=message; };
  let activeId;
  try { activeId=localStorage.getItem('lacuna:current'); } catch {}
  let plan=PLANS.find(p => p.id === activeId) || PLANS[2];
  let book=Notebook.read(plan);
  let selected=null;
  let specimen=null;
  const tabs=new Map();

  function element(type,attrs={},text) {
    const el=document.createElement(type);
    Object.entries(attrs).forEach(([key,value]) => el.setAttribute(key,value));
    if (text !== undefined) el.textContent=text;
    return el;
  }

  function remember() { Notebook.save(plan,book); }
  function setGrid(grid) {
    if (!same(grid,book.grid)) {
      book.undo.push(book.grid);
      if (book.undo.length>50) book.undo.shift();
      book.grid=grid.map(r => r.slice());
    }
    selected=null;
    specimen=null;
    remember();
    draw();
  }

  function chooseCell(row,col) {
    if (!selected || selected.row !== row) {
      selected={row,col};
      book.row=row;
      specimen=null;
      announce('已选'+rowName(row)+'、'+pad(col+1)+'号。再选同一行的另一个格。');
    } else if (selected.col === col) {
      selected=null;
      announce('已取消选择');
    } else if (book.grid[row][selected.col] === book.grid[row][col]) {
      selected={row,col};
      announce('两个格的安排相同。请选择这一行的另一种分盘安排。');
    } else {
      const first=selected.col;
      setGrid(Protocol.exchange(book.grid,row,first,col));
      announce('已交换'+rowName(row)+'的'+pad(first+1)+'与'+pad(col+1)+'号。'+$('statusText').textContent);
      return;
    }
    remember();
    draw();
  }

  function drawGrid(analysis) {
    const focused=document.activeElement?.closest('#grid [data-col]');
    const marker=focused && [focused.dataset.row,focused.dataset.col];
    const scroll=$('grid').parentElement.scrollLeft;
    const table=$('grid');
    table.replaceChildren();
    table.setAttribute('aria-label',plan.title+'的称量安排');
    const head=table.createTHead().insertRow();
    head.append(element('th',{scope:'col'},'行 / 片'));
    const body=table.createTBody();
    const witnessGroup=analysis.groups.find(g=>g.worlds.length>1);
    const marked=new Set(witnessGroup?.worlds.slice(0,2).map(w=>w.coin));
    for(let c=0;c<plan.n;c++) head.append(element('th',{scope:'col','data-witness':marked.has(c)},pad(c+1)));
    for (const [row,values] of book.grid.entries()) {
      const tr=body.insertRow();
      tr.dataset.active=String(row===book.row);
      const th=element('th',{scope:'row'},pad(row+1));
      if (row===book.missing) { th.title='模拟丢失此行读数'; th.append(element('small',{class:'row-lost'},'缺')); }
      tr.append(th);
      values.forEach((v,col)=>{
        const picked=selected?.row===row && selected.col===col;
        const b=element('button',{'data-row':row,'data-col':col,'data-value':v,'aria-pressed':picked,
          'aria-label':rowName(row)+'，'+pad(col+1)+'号，'+(v===0?'盘外':placement(v)+'盘')},placement(v));
        b.onclick=()=>chooseCell(row,col);
        const td=tr.insertCell();
        td.append(b);
      });
    }
    table.parentElement.scrollLeft=scroll;
    if (marker) table.querySelector('[data-row="'+marker[0]+'"][data-col="'+marker[1]+'"]')?.focus({preventScroll:true});
    $('editTip').textContent=selected
      ? '已选'+rowName(selected.row)+' · '+pad(selected.col+1)+'号。再点同一行另一种分盘的格位。'
      : '点选同一行的两个格，交换这两枚铸片的分盘安排。';
  }

  function drawScale() {
    const row=book.grid[book.row];
    const ids=value=>row.flatMap((v,i)=>v===value?[i]:[]);
    const left=ids(1), right=ids(-1);
    const result=specimen ? row[specimen.coin]*specimen.sign : null;
    Instrument.render($('scaleSvg'),{left,right,result});
    const panText=arr=>arr.map(i=>pad(i+1)).join(' · ');
    $('leftText').textContent='左盘  '+panText(left);
    $('rightText').textContent='右盘  '+panText(right);
    $('sampleState').textContent=specimen ? Decoder.label(specimen)+' → '+reading(result) : rowName(book.row)+'分盘';
    $('scaleSvg').setAttribute('aria-label',rowName(book.row)+'：左盘 '+panText(left)+'，右盘 '+panText(right)+'。'+$('sampleState').textContent);
  }

  function drawReport(analysis) {
    $('planTitle').textContent=plan.title;
    $('planEn').textContent=plan.en;
    $('statusText').dataset.good=String(analysis.robust);
    $('statusText').textContent=analysis.robust?'✓ 可容错 · 任意缺一行均可辨认':'◌ 待校订 · 有异常会留下相同读数';
    $('uniqueCount').textContent=analysis.unique;
    $('totalCount').textContent='/ '+(2*plan.n);
    $('minDistance').textContent=analysis.minDistance;
    const area=$('collision');
    const group=analysis.groups.find(g=>g.worlds.length>1);
    area.replaceChildren(element('h3',{},group?'同码反例':'译码核对'));
    const pair=group ? group.worlds.slice(0,2) : [analysis.worlds[0],analysis.worlds.at(-1)];
    area.append(element('p',{},group
      ? '以下两种异常会留下同一串可见读数。点选一个假设，在天平上查看它的表现。'
      : '按当前保留的读数，每种异常都能单独辨认。点选假设可在天平上试读。'));
    const buttons=element('div',{class:'pair-buttons'});
    pair.forEach((w,index)=>{
      const btn=element('button',{'data-pair':'','aria-pressed':specimen?.coin===w.coin && specimen?.sign===w.sign},Decoder.label(w));
      btn.onclick=()=>{
        specimen=specimen?.coin===w.coin && specimen?.sign===w.sign?null:w;
        drawScale();
        drawReport(analysis);
        area.querySelectorAll('[data-pair]')[index]?.focus({preventScroll:true});
        announce($('sampleState').textContent);
      };
      buttons.append(btn);
    });
    area.append(buttons);
    if (specimen) {
      const local=element('p',{class:'local-preview'},rowName(book.row)+'试读：'+$('sampleState').textContent+'  ');
      local.append(element('a',{href:'#instrument'},'查看天平 ↑'));
      area.append(local);
    }
    if (group) {
      const key=element('div',{class:'reading-strip','aria-label':'相同的可见读数'});
      group.worlds[0].word.forEach((value,i)=>{
        const chip=element('span',{class:'reading-chip'+(i===book.missing?' lost':'')},i===book.missing?'缺':reading(value));
        chip.title=rowName(i);
        key.append(chip);
      });
      area.append(key);
      const [a,b]=pair;
      const missing=book.missing;
      const explanation=missing>=0 && a.word[missing]!==b.word[missing]
        ? '在丢失的'+rowName(missing)+'，这两个假设原本分别读作「'+reading(a.word[missing])+'」和「'+reading(b.word[missing])+'」。其余各行完全相同。'
        : '这两个假设的完整读数也相同。改变其中一枚铸片的安排，才有机会区分它们。';
      area.append(element('p',{class:'witness-note'},explanation));
    } else if (!analysis.robust) {
      const row=analysis.rowPairs.findIndex(n=>n>0);
      const investigate=element('button',{class:'trace'},'检查'+rowName(row)+'丢失时的重码 →');
      investigate.onclick=()=>changeMissing(row);
      area.append(investigate);
    }
  }

  function drawDictionary(analysis) {
    $('lookupCount').textContent=analysis.groups.length+' 组可见读数';
    const output=$('codeList'); output.replaceChildren();
    analysis.groups.forEach(g=>{
      const row=element('div',{class:'decode-row','data-ambiguous':g.worlds.length>1});
      row.append(element('code',{},Array.from(g.key,toReading).join(' / ')),
        element('span',{},g.worlds.map(Decoder.label).join('、')));
      output.append(row);
    });
  }
  function draw() {
    const analysis=Protocol.analyze(book.grid,book.missing);
    for (const [id,tab] of tabs) tab.setAttribute('aria-current',String(id===plan.id));
    $('rowSelect').value=book.row;
    $('missing').value=book.missing;
    $('undoBtn').disabled=!book.undo.length;
    $('resetBtn').disabled=same(book.grid,plan.initial);
    drawGrid(analysis);
    updateGridHint();
    drawScale();
    drawReport(analysis);
    drawDictionary(analysis);
  }

  function updateGridHint() {
    const frame=$('grid').parentElement;
    $('gridHint').hidden=frame.scrollWidth<=frame.clientWidth+1;
    $('gridHint').textContent='↔ 左右滑动查看全部 '+plan.n+' 枚铸片';
  }

  window.addEventListener('resize',updateGridHint);
  function selectors() {
    $('rowSelect').replaceChildren();
    $('missing').replaceChildren(new Option('保留全部读数','-1'));
    book.grid.forEach((_,i)=>{
      $('rowSelect').add(new Option(rowName(i),String(i)));
      $('missing').add(new Option(rowName(i)+'丢失',String(i)));
    });
  }
  function changeMissing(i) {
    book.missing=i;
    specimen=null;
    remember();
    draw();
  }
  function openPlan(p) {
    plan=p; book=Notebook.read(p); selected=null; specimen=null;
    try { localStorage.setItem('lacuna:current',p.id); } catch {}
    selectors(); draw();
    announce('已打开'+p.title);
  }
  PLANS.forEach(p=>{
    const button=element('button',{'data-plan':p.id});
    button.append(element('b',{},p.title),element('small',{},p.good.length+' 行 / '+(p.n*2)+' 种异常'));
    tabs.set(p.id,button); button.onclick=()=>openPlan(p); $('planList').append(button);
  });
  $('rowSelect').onchange=()=>{book.row=Number($('rowSelect').value); selected=null; remember(); draw();};
  $('missing').onchange=()=>changeMissing(Number($('missing').value));
  $('undoBtn').onclick=()=>{
    const prev=book.undo.pop();
    if (!prev) return;
    book.grid=prev; selected=null; specimen=null; remember(); draw(); announce('已撤回一个版本');
  };
  function confirmChange(load) {
    $('confirmTitle').textContent=load?'载入这张谱的校准范本？':'恢复这张谱的待校初稿？';
    $('confirmBody').textContent='这会替换当前分盘安排。之后可用「撤回交换」回到当前版本。';
    $('loadConfirm').hidden=!load; $('resetConfirm').hidden=load;
    $('confirmDialog').showModal();
  }
  $('verifiedBtn').onclick=()=>confirmChange(true);
  $('resetBtn').onclick=()=>confirmChange(false);
  $('loadConfirm').onclick=()=>{ $('confirmDialog').close(); setGrid(plan.good); announce('已载入可容错范本'); };
  $('resetConfirm').onclick=()=>{ $('confirmDialog').close(); setGrid(plan.initial); announce('已恢复初稿'); };
  $('downloadBtn').onclick=()=>{ Decoder.download(plan,book.grid); announce('已生成称量谱和译码表'); };
  $('helpBtn').onclick=()=>$('helpDialog').showModal();
  document.querySelectorAll('[data-close]').forEach(b=>b.onclick=()=>b.closest('dialog').close());
  window.addEventListener('storage',e=>{
    if(e.key==='protocol-notebook:v1:'+plan.id){book=Notebook.read(plan);selected=null;specimen=null;draw();}
  });
  selectors(); draw();
})();
