(() => {
  'use strict';
  const M=PortModel,A=PortArt,$=s=>document.querySelector(s);
  const room=$('#app'), key='port-of-masks.edition.v1';
  const folds=['Face','Coat','Gait'], tips=['Give the harbour a face. Draw on the block, swap it, or choose blank paper.','Join the two marks at the top. Give the figure a coat, a bell or a net.','Start at the two marks. Decide how this creature crosses the quay.'];
  const inks=['Lampblack','Vermilion','Verdigris'],seams=['Narrow','Broad','Lean left','Lean right'];
  let doc=M.fresh(), gallery=false,act=0,ink=0,width=1,undos=[],stroke=null,cursor=[180,80],storageProblem='',timer;
  try{const saved=localStorage.getItem(key);if(saved)doc=M.restore(saved);}catch{storageProblem='Autosave unavailable or unreadable';}
  function notify(msg){clearTimeout(timer);$('#notice').textContent=msg;timer=setTimeout(()=>$('#notice').textContent='',4000);}
  function save(){try{localStorage.setItem(key,JSON.stringify(doc));storageProblem='';}catch{storageProblem='Save a file to keep this drawing';}$('#saveStatus').textContent=storageProblem||'Saved on this device';}
  const buttons=(label,action,cls='secondary')=>'<button class="'+cls+'" data-do="'+action+'">'+label+'</button>';
  const opts=(labels,n,base=0)=>labels.map((s,i)=>'<option value="'+(i+base)+'"'+(i+base===n?' selected':'')+'>'+s+'</option>').join('');
  function resetTools(){stroke=null;cursor=[180,80];undos=doc.stage==='draw'?doc.panels[doc.index].strokes.map(()=>({type:'stroke'})):[];}
  resetTools();
  function title(k,h,desc){return '<div class="intro"><div><p class="eyebrow">'+k+'</p><h1>'+h+'</h1></div><p>'+desc+'</p></div>';}
  function screen(){
    $('#deskNav').setAttribute('aria-current',gallery?'false':'page');$('#galleryNav').setAttribute('aria-current',gallery?'page':'false');
    $('#galleryNav').disabled=doc.stage==='closed';$('#fileActions').hidden=gallery;
    $('#saveStatus').textContent=storageProblem||'Local drawing table';
    if(gallery){renderGallery();return;}
    const v=M.project(doc);
    if(v.stage==='closed'){
      const last=v.index===2;
      room.innerHTML='<section class="keeper"><div class="closedpaper" aria-hidden="true"></div><p class="eyebrow">Fold '+(v.index+1)+' sealed</p><h1>'+(last?'Gather at the table.':'Pass the sheet.')+'</h1><p>'+(last?'All three folds are closed. Bring everyone back for the reveal.':'Give the device to artist '+(v.index+2)+'. The previous drawing is covered.')+'</p>'+buttons(last?'Unfold the mask':'I’m artist '+(v.index+2)+' · Open fold','open','primary')+'</section>';
      return;
    }
    if(v.stage==='revealed'){renderReveal();return;}
    const i=v.index,p=v.panel;
    room.innerHTML=title('A three-fold drawing game','Port of Masks','Three artists share one sheet. Draw a fold, leave two seam marks, then pass the device.')+
      '<section class="workgrid"><div><div class="desk"><div class="statusline"><span>Drawing table</span><span>Fold '+(i+1)+' / 3</span></div><div class="sheet"><div class="folio"><span>Harbour relief</span><em>'+folds[i]+'</em></div><div class="canvaswrap"><svg id="board" role="application" aria-label="Draw the '+folds[i].toLowerCase()+' fold" aria-describedby="keys" tabindex="0" viewBox="0 0 360 160"></svg></div><div class="seamline">'+(i<2?'Outgoing seam':'End of sheet')+'</div></div><div class="folded" aria-hidden="true"></div><div class="caption">'+(['The face above the tide.','What the harbour carries.','The last step off the quay.'][i])+'<span>'+['I','II','III'][i]+' / III</span></div></div><details class="help"><summary>Keyboard drawing &amp; seam marks</summary><p id="keys">Tab to the sheet. Use arrow keys to move, Shift for larger steps, and Space to start or finish a line. Escape cancels an unfinished line. The two black marks at each join guide the drawing across folds.</p></details></div>'+
      '<div class="controls"><p class="kicker">Artist '+(i+1)+' · Private fold</p><h2>Draw the '+folds[i].toLowerCase()+'</h2><p class="instructions">'+tips[i]+'</p><div class="field"><label for="block">Relief block</label><select id="block">'+opts(['Blank paper',...A.titles[i]],p.block,-1)+'</select></div><div class="field"><span>Drawing ink</span><div class="tools">'+inks.map((n,j)=>'<button class="swatch" data-do="ink'+j+'" style="--color:'+M.COLORS[j]+'" aria-label="'+n+'" title="'+n+'" aria-pressed="'+(j===ink)+'"></button>').join('')+'<select aria-label="Line width" id="width">'+opts(['Fine','Medium','Broad'],width)+'</select></div></div>'+
      (i<2?'<div class="field"><label for="seam">Leave seam</label><select id="seam">'+opts(seams,p.seam)+'</select></div>':'')+
      '<div class="actions">'+buttons(i===2?'Seal final fold':'Seal &amp; pass','seal','primary')+buttons('Undo','undo','plain')+'</div></div></section>';
    refreshBoard();bindBoard();
  }
  function refreshBoard(){
    const board=$('#board');if(!board)return;
    const v=M.project(doc), i=v.index, pan=v.panel;
    const guide=(pair,y)=>pair.map(x=>{
      const tip=y===1?6:154, base=y===1?1:159;
      return '<path d="M'+(x-4)+' '+base+'L'+x+' '+tip+'L'+(x+4)+' '+base+'" fill="none" stroke="'+A.cream+'" stroke-width="3.5"/><path d="M'+(x-4)+' '+base+'L'+x+' '+tip+'L'+(x+4)+' '+base+'" fill="none" stroke="'+A.red+'" stroke-width="1.8"/>';
    }).join('');
    board.innerHTML=A.band(i,pan,v.incoming,'liveFold')+
      (i&&v.incoming?guide(v.incoming,1):'')+(i<2?guide(M.SEAMS[pan.seam],159):'')+
      '<g id="liveMark"></g><g id="crosshair" pointer-events="none"></g>';
    $('#app [data-do=undo]').disabled=!undos.length;
    $('#app [data-do=seal]').disabled=pan.block<0&&!pan.strokes.length;
    live();
  }
  function live(){
    const board=$('#board');if(!board)return;
    $('#liveMark').innerHTML=stroke?A.marks([stroke]):'';
    const [x,y]=cursor;
    $('#crosshair').innerHTML=board.matches(':focus-visible')?'<g transform="translate('+x+' '+y+')" fill="none"><circle r="6" stroke="white" stroke-width="3"/><circle r="6" stroke="#ac422e" stroke-width="1.3"/><path d="M-10 0h5m10 0h5M0 -10v5m0 10v5" stroke="#162f32" stroke-width="1.4"/></g>':'';
  }
  function point(ev){const svg=$('#board'),pt=svg.createSVGPoint();pt.x=ev.clientX;pt.y=ev.clientY;const pos=pt.matrixTransform(svg.getScreenCTM().inverse());return [Math.round(Math.min(360,Math.max(0,pos.x))),Math.round(Math.min(160,Math.max(0,pos.y)))];}
  function begin(xy){if(doc.panels[doc.index].strokes.length>=120){notify('This fold holds 120 marks. Undo one to add another.');return;}stroke={ink,width,points:[xy]};live();}
  function append(xy){if(!stroke)return;const last=stroke.points.at(-1);if(last[0]===xy[0]&&last[1]===xy[1])return;if(stroke.points.length<800)stroke.points.push(xy);else stroke.points[799]=xy;live();}
  function finish(){if(!stroke)return;doc.panels[doc.index].strokes.push(stroke);stroke=null;undos.push({type:'stroke'});save();refreshBoard();}
  function bindBoard(){
    const b=$('#board'); let pointer=null;
    b.onpointerdown=e=>{if(pointer!==null||e.button!==0)return;if(stroke)finish();pointer=e.pointerId;b.setPointerCapture(pointer);cursor=point(e);begin(cursor);};
    b.onpointermove=e=>{if(e.pointerId===pointer){cursor=point(e);append(cursor);}};
    b.onpointerup=e=>{if(e.pointerId===pointer){append(point(e));pointer=null;finish();}};
    b.onpointercancel=e=>{if(e.pointerId===pointer){pointer=null;stroke=null;live();}};
    b.onfocus=live;b.onblur=()=>{if(stroke&&pointer===null)finish();live();};
    b.onkeydown=e=>{
      const moves={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],ArrowDown:[0,1]};
      if(moves[e.key]){e.preventDefault();const step=e.shiftKey?12:3;cursor=cursor.map((v,i)=>Math.max(0,Math.min(i?160:360,v+moves[e.key][i]*step)));append([...cursor]);live();}
      if(e.code==='Space'&&!e.repeat){e.preventDefault();if(stroke)finish();else begin([...cursor]);}
      if(e.key==='Escape'){stroke=null;live();}
    };
  }
  function undo(){const a=undos.pop();if(!a)return;const p=doc.panels[doc.index];if(a.type==='stroke')p.strokes.pop();else p[a.type]=a.before;save();screen();const el=$('[data-do=undo]');(el.disabled?$('#board'):el).focus();}
  function renderGallery(){
    room.innerHTML=title('Original procession · Tide table','Three at the quay','Select a performer for its movement score. Print the three together as a harbour broadside.')+
      '<div class="pantry">'+A.moments.map((m,i)=>'<button class="poster" data-do="act'+i+'" aria-pressed="'+(act===i)+'"><svg aria-hidden="true" viewBox="50 0 260 480">'+A.figure(A.demo(i),'poster'+i+'f')+'</svg><b>'+m.name+'</b><small>'+m.time+' · QUAYSIDE</small></button>').join('')+'</div><div class="score"><div><div class="kicker">Movement score · '+A.moments[act].time+'</div><p>'+A.moments[act].score+'</p></div><div class="actions">'+buttons('Export procession SVG','lineup','primary')+'</div></div>';
  }
  function renderReveal(){
    room.innerHTML=title('The unfolded edition','The reveal','Three private folds now share the same paper. Name the figure and take a print home.')+
      '<section class="proof"><div class="proofPaper">'+A.print(doc)+'</div><div class="revealside"><p class="kicker">Exhibition proof</p><h2>Your harbour visitor</h2><label class="name"><span class="guideLabel">Name on print</span><input id="editionName" maxlength="48" value="'+A.escape(doc.name)+'"></label><div class="actions">'+buttons('Export print SVG','print','primary')+buttons('Save drawing file','save')+'</div><div class="bottom">'+buttons('Start another mask','new','plain')+'</div></div></section>';
  }
  function download(name,text,mime){const url=URL.createObjectURL(new Blob([text],{type:mime}));const link=document.createElement('a');link.href=url;link.download=name;link.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}
  function updateName(finalise=true){
    const input=$('#editionName');if(!input)return;
    const name=input.value.trim().replace(/[\u0000-\u001f\u007f]/g,'')||'Harbour visitor';
    if(finalise)input.value=name;
    if(doc.name!==name){doc.name=name;$('.proofPaper').innerHTML=A.print(doc);save();}
  }
  document.addEventListener('input',e=>{if(e.target.id==='editionName'&&!e.isComposing)updateName(false);});
  document.addEventListener('compositionend',e=>{if(e.target.id==='editionName')updateName(false);});
  $('#deskNav').onclick=()=>{if(!gallery)return;gallery=false;screen();};
  $('#galleryNav').onclick=()=>{if(doc.stage==='closed')return;gallery=true;screen();};
  document.addEventListener('change',e=>{
    const id=e.target.id;
    if(id==='editionName'){updateName();return;}
    if(gallery||doc.stage!=='draw')return;
    const p=doc.panels[doc.index];
    if(id==='width'){width=Number(e.target.value);return;}
    if(id==='block'||id==='seam'){undos.push({type:id,before:p[id]});p[id]=Number(e.target.value);save();refreshBoard();}
  });
  document.addEventListener('click',e=>{
    const b=e.target.closest('[data-do]');if(!b)return;
    const action=b.dataset.do;
    if(action==='import'){$('#file').click();return;}
    if(action==='save'){if(doc.stage==='revealed')updateName();download('harbour-edition.json',JSON.stringify(doc),'application/json');return;}
    if(gallery){
      if(action==='lineup')download('tide-table-procession.svg',A.print(null,true),'image/svg+xml');
      if(action.startsWith('act')){act=Number(action.slice(3));renderGallery();$('[data-do=act'+act+']').focus();}
      return;
    }
    if(action==='print'&&doc.stage==='revealed'){updateName();download('harbour-print.svg',A.print(doc),'image/svg+xml');return;}
    if(action==='new'&&doc.stage==='revealed'&&confirm('Start a new mask on this device? Save the current drawing file first if you want to keep it.')){doc=M.fresh();resetTools();save();screen();return;}
    if(action==='open'&&M.open(doc)){resetTools();save();screen();(doc.stage==='draw'?$('#board'):$('#editionName')).focus();return;}
    if(doc.stage!=='draw')return;
    if(action==='seal'&&M.seal(doc)){resetTools();save();$('#notice').textContent='';screen();$('[data-do=open]').focus();return;}
    if(action==='undo'){undo();return;}
    if(action.startsWith('ink')){ink=Number(action.slice(3));document.querySelectorAll('.swatch').forEach((s,i)=>s.setAttribute('aria-pressed',i===ink));}
  });
  $('#file').onchange=async e=>{
    const f=e.target.files[0];e.target.value='';if(!f)return;
    try{if(f.size>3500000)throw Error('The edition exceeds 3.5 MB.');const next=M.restore(await f.text());
      if(!confirm('Open this drawing in place of the current sheet?'))return;
      doc=next;gallery=false;resetTools();save();screen();notify('Drawing opened.');
    }catch(err){notify('Could not open drawing. '+err.message);}
  };
  screen();
})();
