(() => {
  const E = window.PalaceEngine, chambers = window.PalaceCampaign;
  const $ = id => document.getElementById(id);
  const numerals = ['I','II','III','IV','V','VI','VII'];
  const storeKey = 'palace-of-sums.1';
  const nudges = [
    'Start at the right edge. Y + Y ends in Y, with no incoming carry. Which digit can do that?',
    'Two two-letter words make a three-letter word. Look at the new leftmost letter in OUT.',
    'At the right edge, adding N to itself produces N again. Work from that repeating letter.',
    'Double one possible O at a time. Its remainder in base seven must give R, a different digit from O.',
    'RAY is doubled. At the left edge of STAR, S can only come from the previous column’s carry.',
    'Both words begin with F. Look at the extra digit they create at the left edge of TOWER.',
    'Start at the far left. Two four-digit words together make the fifth digit of MONEY.'
  ];
  const publicNotes = [
    'In the next column, B + B (plus any carry from Y) must both produce A and send a carry to D.',
    'Compare the outer columns. The O at the beginning of OUT also appears twice in the units column.',
    'At the middle column, U + U plus the incoming carry ends in O. The next column ends in that same O.',
    'Try the allowed doubles in base seven. A total of seven or more sends one to the next column.',
    'At the right edge, Y + Y must end in T. When it reaches eight, subtract eight and carry one.',
    'T appears at both ends of the addition. Use what the leading carry tells you in the units column.',
    'In the thousands column, S + M plus an incoming carry must produce O while sending a carry into M.'
  ];
  function fresh(p) {
    return {map:{}, selected:E.letters(p)[0], history:[], hints:0, shown:[], note:'', won:false, carries:true};
  }
  const data = {current:0, chambers:{}, cleared:[]};
  function safeMap(p,raw) {
    const map = {};
    if (raw && typeof raw === 'object') for (const [s,d] of Object.entries(raw))
      if (!E.validEntry(p,map,s,d)) map[s]=d;
    return map;
  }
  try {
    const saved=JSON.parse(localStorage.getItem(storeKey) || 'null');
    if (saved && typeof saved==='object') {
      if (Number.isInteger(saved.current) && chambers[saved.current]) data.current=saved.current;
      data.cleared=chambers.filter(p => Array.isArray(saved.cleared) && saved.cleared.includes(p.id)).map(p=>p.id);
      for (const p of chambers) {
        const raw=saved.chambers?.[p.id];
        if (!raw || typeof raw!=='object') continue;
        const s=fresh(p);
        s.map=safeMap(p,raw.map);
        if (E.letters(p).includes(raw.selected)) s.selected=raw.selected;
        if (Array.isArray(raw.history)) s.history=raw.history.slice(-80).map(m=>safeMap(p,m));
        s.hints=[0,1,2].includes(raw.hints)?raw.hints:0;
        s.shown=E.letters(p).filter(k => Array.isArray(raw.shown) && raw.shown.includes(k));
        if (typeof raw.note==='string') s.note=raw.note.slice(0,300);
        // The first Twin Galleries clue was corrected after the original release.
        if (p.id==='twins' && s.hints===1) s.note=nudges[3];
        s.won=raw.won===true && E.isSolved(p,s.map);
        s.carries=raw.carries!==false;
        data.chambers[p.id]=s;
      }
    }
  } catch { /* A damaged or inaccessible store can start a new session. */ }
  function save() {
    try { localStorage.setItem(storeKey,JSON.stringify(data)); }
    catch { $('storage').hidden=false; }
  }
  const puzzle=()=>chambers[data.current];
  const state=()=>data.chambers[puzzle().id] ??= fresh(puzzle());
  function msg(text,kind='') { $('feedback').textContent=text; $('feedback').className=kind; }
  function button(text,attrs={}) {
    const node=document.createElement('button');
    node.textContent=text;
    for (const [key,value] of Object.entries(attrs)) node.setAttribute(key,value);
    return node;
  }
  function span(className,text='') {
    const s=document.createElement('span'); s.className=className; s.textContent=text; return s;
  }
  function focusBack(id) {
    if (id && $(id)) $(id).focus({preventScroll:true});
  }
  function paint() {
    const active=document.activeElement?.id;
    const p=puzzle(), s=state(), keys=E.letters(p), count=Object.keys(s.map).length;
    $('chapter').textContent='Chamber '+numerals[data.current]+' of VII';
    $('title').textContent=p.title;
    $('radix').textContent='Base '+p.base+' · digits 0–'+(p.base-1);
    $('symbol-count').textContent=keys.length+' letters';
    $('overall').textContent=data.cleared.length+'/7';
    $('assigned').textContent=count+' / '+keys.length+' assigned';
    $('show-carries').setAttribute('aria-pressed',String(s.carries));
    $('show-carries').textContent=s.carries?'Carries on':'Carries off';
    const grid=$('equation'), cols=E.columns(p), audit=E.audit(p,s.map);
    grid.replaceChildren(); grid.style.setProperty('--cols',cols.length);
    const carryLabel=span('carry',''); carryLabel.hidden=!s.carries;grid.append(carryLabel);
    for (let i=cols.length-1; i>=0; i--) {
      const el=span('carry'); el.hidden=!s.carries;
      const value=audit[i].incoming;
      const tag=span(i===0 || value===null?'':'known',i===0?'':value===null?'?':String(value));
      el.append(tag);el.setAttribute('aria-label','Column '+(i+1)+' incoming carry '+(value??'unknown'));
      if (i>0) el.title='Incoming carry from the column to the right';
      grid.append(el);
    }
    [p.a,p.b,p.sum].forEach((word,row)=>{
      if (row===2) grid.append(span('sum-line'));
      grid.append(span('op',row===1?'+':''));
      [...word.padStart(cols.length,' ')].forEach((letter,i)=>{
        if(letter===' ') { grid.append(span('empty')); return; }
        const value=s.map[letter];
        const node=button(value??letter,{class:'cell',id:'tile-'+row+'-'+i,'data-letter':letter,
          'aria-pressed':letter===s.selected,'aria-label':letter+(value===undefined?', unassigned':', digit '+value)});
        if(value!==undefined) { const label=document.createElement('small');label.textContent=letter;node.append(label); }
        grid.append(node);
      });
    });
    $('formula').textContent=p.a+' + '+p.b+' = '+p.sum;
    const letters=$('letters'); letters.replaceChildren();
    keys.forEach(letter=>{
      const node=button('',{id:'key-'+letter,'data-letter':letter,'aria-pressed':s.selected===letter,
        'aria-label':'Select '+letter+(s.map[letter]===undefined?', unassigned':', digit '+s.map[letter])});
      node.append(span('key-symbol',letter),span('key-value',s.map[letter]??'–'));
      letters.append(node);
    });
    $('digit-label').textContent='Digits for '+s.selected;
    const digits=$('digits');digits.replaceChildren();
    for(let i=0;i<p.base;i++) {
      const owner=keys.find(k=>s.map[k]===i);
      const node=button(i,{id:'digit-'+i,'data-digit':i,'aria-label':'Assign '+i+' to '+s.selected+(owner?', currently '+owner:'')});
      if (owner) {
        node.className=owner===s.selected?'picked':'occupied';
        const tag=document.createElement('small');tag.textContent=owner;node.append(tag);
      }
      node.disabled=s.won; digits.append(node);
    }
    $('undo').disabled=s.won || !s.history.length;
    $('erase').disabled=s.won || s.map[s.selected]===undefined;
    $('check').replaceChildren(document.createTextNode(s.won?'View result ':'Check inscription '),span('arrow','→'));
    $('hint-text').textContent=s.note || 'Ask for a clue when you need a way in.';
    const revealed=s.shown.includes(s.selected);
    $('hint').textContent=s.hints===0?'Request a hint':s.hints===1?'Next clue':(revealed?'Recall ':'Reveal ')+s.selected;
    $('hint').disabled=s.won;
    if (active && /^(tile-|key-|digit-)/.test(active)) focusBack(active);
  }
  function select(letter) {
    if (!E.letters(puzzle()).includes(letter)) return;
    state().selected=letter;msg('');save();paint();
  }
  function remember() {
    const s=state();
    s.history.push({...s.map});
    if(s.history.length>80) s.history.shift();
  }
  function edit(digit) {
    const s=state();if(s.won) return;
    if (digit!==null) {
      const error=E.validEntry(puzzle(),s.map,s.selected,digit);
      if(error) {msg(error,'bad');return;}
    }
    if(s.map[s.selected]===digit || (digit===null && s.map[s.selected]===undefined)) return;
    remember();
    if(digit===null) delete s.map[s.selected];else s.map[s.selected]=digit;
    save();paint();msg(digit===null?s.selected+' cleared.':s.selected+' assigned '+digit+'.');
  }
  function undo() {
    const s=state();if(s.won || !s.history.length)return;
    s.map=s.history.pop(); save();paint();msg('Last edit undone.');
  }
  function openDialog(title,build) {
    $('dialog-title').textContent=title;const body=$('dialog-body');body.replaceChildren();build(body);
    if (!$('dialog').open) $('dialog').showModal();
    $('close').focus();
  }
  function para(container,text) { const p=document.createElement('p');p.textContent=text;container.append(p); }
  function action(container,label,fn,kind='dialog-next') {
    const b=button(label,{class:kind});b.onclick=fn;container.append(b);
  }
  function studyColumn() {
    const p=puzzle(), s=state(), cols=E.columns(p);
    openDialog('Column study',body=>{
      const label=document.createElement('label'), menu=document.createElement('select');
      label.className='study-select';label.append(span('','From the right'));
      menu.id='study-col';menu.setAttribute('aria-label','Column from the right');
      cols.forEach((_,i)=>{
        const opt=document.createElement('option');
        opt.value=i;opt.textContent='Column '+(i+1)+(i===0?' · units':' · '+p.base**i+'s');menu.append(opt);
      });
      label.append(menu);body.append(label);
      const detail=document.createElement('div');body.append(detail);
      function show(index) {
        detail.replaceChildren();
        const [x,y,z]=cols[index], current=E.audit(p,s.map)[index];
        const value=k=>k===undefined?'0':String(s.map[k]??k);
        const formula=document.createElement('p');formula.className='study-formula';
        formula.textContent=value(x)+' + '+value(y)+' + '+(current.incoming??'?')+' → '+value(z);
        detail.append(formula);
        const place=index===0?'The units start with carry 0.':current.incoming===null?
          'The column to the right has an unknown carry, so 0 and 1 are both trials.':
          'The column to the right contributes carry '+current.incoming+'.';
        para(detail,place);
        if(current.total!==null) {
          para(detail,'Decimal total '+current.total+' writes '+(current.total%p.base)+' in base '+p.base+
            ' and sends '+current.outgoing+' left.'+(current.status==='conflict'?' The digit entered for '+z+' conflicts.':''));
        }
        para(detail,'Explore digit choices that balance this column. Other columns may rule them out.');
        const work=document.createElement('div');detail.append(work);
        const start=button('Explore possibilities',{id:'explore',class:'dialog-next'});
        work.append(start);
        start.onclick=()=>{
          const cases=E.columnCases(p,s.map,index);
          function preview(position,focusId='') {
            work.replaceChildren();
            if(cases.length===0) {
              para(work,'No local choice fits. Change a letter here or revisit the incoming carry.');
              return;
            }
            const row=cases[position], panel=document.createElement('div');
            panel.className='study-scenario';panel.setAttribute('aria-live','polite');
            const cal=document.createElement('p');cal.className='study-equation';
            cal.textContent=row.a+' + '+row.b+' + '+row.incoming+' = '+(row.a+row.b+row.incoming);
            panel.append(span('small-label','Decimal total'));
            panel.append(cal);
            para(panel,'Write '+row.digit+' for '+(z??'the empty place')+' · Carry '+row.outgoing+' left');
            const changes=Object.entries(row.bindings);
            const assignments=changes.map(([k,v])=>k+' = '+v).join(', ');
            para(panel,changes.length?assignments:'All letters in this choice are already entered.');
            work.append(panel);
            const controls=document.createElement('div');controls.className='study-controls';
            const prev=button('Previous',{id:'case-prev',class:'dialog-secondary'});
            const next=button('Next',{id:'case-next',class:'dialog-secondary'});
            prev.disabled=position===0;next.disabled=position===cases.length-1;
            prev.onclick=()=>preview(position-1,position===1?'case-next':'case-prev');
            next.onclick=()=>preview(position+1,position===cases.length-2?'case-prev':'case-next');
            if(cases.length>1) controls.append(prev,span('study-position','Choice '+(position+1)+' of '+cases.length),next);
            else controls.append(span('study-position','One choice fits this column'));
            work.append(controls);
            if(changes.length && !s.won) action(work,'Try these digits',()=>{
              remember();Object.assign(s.map,row.bindings);save();$('dialog').close();paint();
              msg('Trial entered: '+assignments+'. Undo reverts this choice.');
            });
            if(focusId) focusBack(focusId);
            else if(cases.length>1) next.focus({preventScroll:true});
            else work.querySelector('.dialog-next')?.focus({preventScroll:true});
          }
          preview(0);
        };
      }
      menu.onchange=()=>show(Number(menu.value));
      show(0);
    });
  }
  function change(index) {
    data.current=index;save();$('dialog').close();paint();msg('');window.scrollTo({top:0});
  }
  function mapDialog() {
    openDialog('The seven chambers',body=>{
      para(body,data.cleared.length+' of 7 inscriptions decoded. Each chamber keeps its own progress.');
      chambers.forEach((p,i)=>{
        const n=button('',{class:'chamber-item','aria-current':i===data.current});
        n.append(span('',numerals[i]),span('',p.title));
        const t=document.createElement('small');t.textContent=(data.cleared.includes(p.id)?'✓ ':'')+'Base '+p.base;n.append(t);
        n.onclick=()=>change(i);body.append(n);
      });
    });
  }
  function result() {
    const p=puzzle(),s=state(),complete=data.cleared.length===chambers.length;
    const word=w=>[...w].map(ch=>s.map[ch]).join('');
    openDialog(complete?'Palace decoded':'Chamber decoded',body=>{
      para(body,word(p.a)+' + '+word(p.b)+' = '+word(p.sum)+' in base '+p.base+'.');
      para(body,data.cleared.length+' of 7 chambers decoded.');
      if(!complete) {
        let next=(data.current+1)%chambers.length;
        while(data.cleared.includes(chambers[next].id)) next=(next+1)%chambers.length;
        action(body,'Enter '+chambers[next].title.replace(/^The /,'the '),()=>change(next));
      } else action(body,'Visit chambers',mapDialog);
      action(body,'Replay chamber',()=>{ data.chambers[p.id]=fresh(p);change(data.current); },'dialog-secondary');
    });
  }
  function check() {
    const p=puzzle(),s=state();
    if(s.won) {result();return;}
    const cols=E.audit(p,s.map), bad=cols.findIndex(c=>c.status==='conflict');
    if (bad!==-1) {msg('Column '+(bad+1)+' from the right does not balance in base '+p.base+'.','bad');return;}
    const remaining=E.letters(p).length-Object.keys(s.map).length;
    if (remaining) {msg(remaining+' letter'+(remaining===1?' remains':'s remain')+' unassigned.','');return;}
    if (!E.isSolved(p,s.map)) {msg('The last column carries beyond the inscription.','bad');return;}
    s.won=true;
    if(!data.cleared.includes(p.id)) data.cleared.push(p.id);
    save();paint();msg('Inscription decoded.','good');result();
  }
  function hint() {
    const s=state(),p=puzzle();
    if (s.won)return;
    if(s.hints===0) { s.note=nudges[data.current];s.hints++; }
    else if(s.hints===1) { s.note=publicNotes[data.current];s.hints++; }
    else {
      const value=E.solve(p,{},1)[0][s.selected];
      s.note=s.selected+' stands for '+value+' in this inscription.';
      if (!s.shown.includes(s.selected)) s.shown.push(s.selected);
    }
    save();paint();
  }
  $('equation').onclick=$('letters').onclick=e=>{const n=e.target.closest('[data-letter]');if(n)select(n.dataset.letter);};
  $('digits').onclick=e=>{const n=e.target.closest('[data-digit]');if(n)edit(Number(n.dataset.digit));};
  $('check').onclick=check;$('erase').onclick=()=>edit(null);$('undo').onclick=undo;
  $('show-carries').onclick=()=>{state().carries=!state().carries;save();paint();};
  $('study').onclick=studyColumn;
  $('hint').onclick=hint;$('chambers').onclick=mapDialog;$('close').onclick=()=>$('dialog').close();
  $('rules').onclick=()=>openDialog('How to decode',body=>{
    para(body,'Replace every letter with a digit. The same letter always means the same digit. Different letters must use different digits. A word with more than one letter cannot begin with zero.');
    para(body,'Add from right to left. Each column takes the carry from its right. A total reaching the base sends one to the next column. In base four, 3 + 2 writes 1 and carries 1. A question mark means there is not enough information to compute a carry.');
    para(body,'Study a column lets you explore one column, including trial incoming carries. A choice may still conflict elsewhere. Try these digits enters just the new letters. Undo removes the whole trial.');
    para(body,'Tap any letter, then a digit. On a keyboard, type a letter to select it, type a number to assign it, and use Backspace to clear it. Undo reverses your last edit.');
    para(body,'Check the inscription to open the next chamber. Notes offer two clues before you may reveal the selected letter. Your progress is saved in this browser.');
  });
  document.addEventListener('keydown',e=>{
    if($('dialog').open || e.ctrlKey || e.altKey || e.metaKey || e.isComposing) return;
    if(/^[0-9]$/.test(e.key)) { e.preventDefault();edit(Number(e.key)); }
    else if(/^[a-z]$/i.test(e.key) && E.letters(puzzle()).includes(e.key.toUpperCase())) { e.preventDefault();select(e.key.toUpperCase()); }
    else if(e.key==='Backspace' || e.key==='Delete') {e.preventDefault();edit(null);}
  });
  paint();
  if(state().won) msg('Inscription decoded.','good');
})();
