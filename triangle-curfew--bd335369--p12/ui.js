(function(){
  'use strict';
  const g=window.Curfew, $=id=>document.getElementById(id), colors=['朱方','青方'];
  const modes={local:'同屏双人',cpu:'挑战电脑',p0:'残局一',p1:'残局二',p2:'残局三'};
  const coords=window.MapPoints;
  let mode='local', history=[], cursor=0, selected=[], notice='', hint=null, timer=null;
  const puzzle=()=>mode[0]==='p'?window.Puzzles[Number(mode[1])]:null;
  const atLive=()=>cursor===history.length;
  const state=()=>g.replay(history.slice(0,cursor));
  const human=()=>puzzle()?puzzle().moves.length%2:0;
  const automatic=s=>atLive() && s.lost===null && mode!=='local' && s.moves.length%2!==human();
  function svgLine(edge,style){const [a,b]=[...edge].map(x=>coords[x]);return `<line class="${style}" x1="${a[0]}" y1="${a[1]}" x2="${b[0]}" y2="${b[1]}"/>`;}
  function render(){
    const s=state(), turn=cursor%2, terminal=s.lost!==null, past=!atLive(), auto=automatic(s);
    const who=terminal?s.lost:turn, edge=selected.length===2?g.pair(...selected):null;
    const triangles=s.triangles.map(t=>`<polygon points="${[...t].map(c=>coords[c].join(',')).join(' ')}" fill="${s.lost===0?'#ff906d':'#8ee0d5'}" fill-opacity=".23"/>`).join('');
    const painted=s.moves.map((e,i)=>svgLine(e,'wireShadow')+(past && i===cursor-1?svgLine(e,'inspected'):'')+svgLine(e,'wire'+i%2)).join('');
    $('wires').innerHTML=triangles+g.edges.map(e=>svgLine(e,'waterline')).join('')+painted+(edge?svgLine(edge,'proposal'):'');
    for(const lamp of g.lamps){const b=$('lamp'+lamp);b.disabled=terminal||past||auto;b.setAttribute('aria-pressed',String(selected.includes(lamp)));}
    $('selectionlabel').textContent=past?'棋谱回放':terminal?'最终航线':'航线预览';
    $('selection').textContent=past?(cursor?`第 ${cursor} 手 · ${colors[(cursor-1)%2]} ${s.moves.at(-1)}`:'第 0 手 · 空盘'):terminal?s.moves.at(-1).split('').join(' — '):selected.length?selected.join(' — ')+(edge?'':' — ？'):'选择第一座灯';
    $('commit').disabled=!edge||terminal||past||auto;
    $('commit').hidden=terminal||past; $('preloss').hidden=!terminal; $('chartNav').hidden=!past;
    $('chartPrev').disabled=cursor===0;
    $('chartmode').textContent=modes[mode]+(puzzle()?' · '+puzzle().name:'');
    const shownPlayer=terminal?1-s.lost:past&&cursor?(cursor-1)%2:who;
    $('turnicon').classList.toggle('teal',shownPlayer===1);
    $('turnnumber').textContent=terminal?`第 ${cursor} 手 · 终局`:past?`回看第 ${cursor} 手`:`第 ${cursor+1} 手 · ${who===0?'实线':'虚线'}`;
    $('turnname').textContent=terminal?`${colors[1-s.lost]}获胜`:past?'回放中':auto?`${colors[who]}电脑思考中`:`${colors[who]}接线`;
    $('feedback').textContent=notice||(past?(cursor?'金色轮廓标出刚接通的边。可在海图下逐手回看。':'这是第一手之前的空盘。按海图下方右箭头继续。'):terminal?`${colors[s.lost]}接通 ${s.moves.at(-1)}，闭合了自己的三角。`:auto?'电脑正在选择航线。':edge?'检查预览，然后确认接线。':selected.length?'选择另一座灯，预览航线。':'点选两座灯，预览后确认接线。');
    $('occupied').textContent=cursor;$('remaining').textContent=15-cursor;
    $('hint').disabled=terminal||past||auto;
    const an=$('analysis');an.hidden=!hint;
    if(hint){an.replaceChildren();const title=document.createElement('strong');title.textContent=hint.exact?(hint.win?'精确提示 · 可保胜':'精确提示 · 延迟败局'):'开局估计 · 当手安全';an.append(title);
      const text=document.createElement('p');text.textContent=hint.exact?`建议 ${hint.line[0]}。双方各自求最快胜、最迟败，${hint.line.length} 手后封盘。`:`建议 ${hint.line[0]}。根据双方剩余安全边估计，未求解整局。`;an.append(text);
      if(hint.exact){const pv=document.createElement('div');pv.className='sampleline';pv.textContent=hint.line.join(' → ');an.append(pv);
        const compare=document.createElement('button');compare.id='compare';compare.className='inkbtn';compare.textContent='比较所有首手 →';compare.onclick=()=>window.openCurfewStudy(s);an.append(compare);}}
    const cert=$('certificate');cert.hidden=!terminal;
    if(terminal){
      cert.innerHTML='<strong>败局证书</strong><p>点一条边，回看它接通的那一手。</p>';
      for (const [a,b,c] of s.triangles) {
        const row=document.createElement('div');row.className='cert-row';
        const title=document.createElement('b');title.textContent=a+b+c;row.append(title);
        for(const edge of [a+b,b+c,a+c]) {
          const n=s.moves.indexOf(edge)+1, button=document.createElement('button');
          button.dataset.ply=n;button.textContent=`${edge} · ${n}`;
          button.setAttribute('aria-label',`回看 ${a+b+c} 的 ${edge}，第 ${n} 手`);
          button.onclick=()=>{seek(n);$(atLive()?'preloss':'chartLive').focus();};
          row.append(button);
        }
        cert.append(row);
      }
      if(puzzle()){const optimal=g.best(g.replay(puzzle().moves));const passed=optimal.win?s.lost!==human():s.moves.length-puzzle().moves.length===optimal.line.length;const result=document.createElement('b');result.textContent=passed?'残局目标达成':'本次未达成残局目标';cert.append(result);}}
    $('mission').textContent=puzzle()?puzzle().goal+` 你执${colors[human()]}，电脑应答。`:mode==='cpu'?'你执朱方先手。剩八条航线起，电脑精确搜索。':'两人共用一张海图，朱方先手。';
    $('viewstate').textContent=`${past?'回放':'实况'} · 第 ${cursor} / ${history.length} 手`+(puzzle()?` · 前 ${puzzle().moves.length} 手为残局前史`:'');
    $('cursor').max=history.length;$('cursor').value=cursor;$('cursor').disabled=!history.length;
    $('prev').disabled=cursor===0;$('next').disabled=!past;$('live').disabled=!past;
    const list=$('moves');list.replaceChildren();history.forEach((e,i)=>{const li=document.createElement('li'),b=document.createElement('button'); b.textContent=`${i+1} ${e}`;b.className=i+1===cursor?'current':'';b.title=`第 ${i+1} 手 ${colors[i%2]} ${e}`;b.onclick=()=>seek(i+1);li.append(b);list.append(li);});
  }
  function clearPreview(){selected=[];hint=null;notice='';}
  function advance(edge){const next=g.play(state(),edge);history=next.moves;cursor=history.length;clearPreview();render();schedule();}
  function schedule(){clearTimeout(timer);if(automatic(state())) timer=setTimeout(()=>{if(automatic(state()))advance(g.advise(state()).line[0]);},340);}
  function seek(n){clearTimeout(timer);cursor=n;clearPreview();render();schedule();}
  function start(m){clearTimeout(timer);mode=m;history=puzzle()?[...puzzle().moves]:[];seek(history.length);}
  function choose(letter){const s=state();if(!atLive()||s.lost!==null||automatic(s))return;notice='';hint=null;
    if(selected.length!==1){selected=[letter];}else if(selected[0]===letter){selected=[];}else{const edge=g.pair(selected[0],letter);
      if(!g.free(s).includes(edge))notice=`${edge} 已接通，请改选另一座灯。`;
      else selected.push(letter);}
    render();}
  for(const letter of g.lamps)$('lamp'+letter).onclick=()=>choose(letter);
  $('commit').onclick=()=>{if(!$('commit').disabled)advance(g.pair(...selected));};
  $('hint').onclick=()=>{hint=g.advise(state());render();};
  $('preloss').onclick=()=>{seek(history.length-1);$('chartLive').focus();};
  $('chartPrev').onclick=()=>seek(cursor-1);
  $('chartNext').onclick=()=>{seek(cursor+1);if(atLive())$(state().lost!==null?'preloss':'lampA').focus();};
  $('chartLive').onclick=()=>{seek(history.length);$(state().lost!==null?'preloss':'lampA').focus();};
  $('prev').onclick=()=>seek(cursor-1);$('next').onclick=()=>seek(cursor+1);$('live').onclick=()=>seek(history.length);
  $('cursor').oninput=e=>seek(Number(e.target.value));$('start').onclick=()=>start($('mode').value);
  const dialog=$('dialog');
  function modal(html){$('dialogcontent').innerHTML=html;dialog.showModal();}
  $('rules').onclick=()=>modal(`<h2>玩法说明</h2><p>两人轮流选择两座不同的灯，确认后，航线归这一方所有。朱方用实线，青方用虚线。线段可以穿过其他航线，只有 A 至 F 六座灯能作三角的顶点。</p><p>一条新线连上自己已有的两条线，形成三角，当手立即输。一次接线可能同时闭合多个三角，败局证书会列出每个三角的三条边。</p><p>键盘可用 A–F 选灯，按 Enter 确认。也可用 Tab 切换控件、空格操作灯位。用棋谱滑杆、箭头或任一手编号回看。</p><p>残局按最短手数求胜；无法取胜时按最长手数延迟败局。提示展示一条可逐手验证的变化。</p>`);
  $('exchange').onclick=()=>{modal('<h2>航线棋谱</h2><p>复制本局棋谱即可留存。粘贴另一局棋谱，载入后从第一手开始回看。</p><label for="share">棋谱代码</label><textarea id="share" spellcheck="false"></textarea><div class="modal-actions"><button id="copy">复制棋谱</button><button id="read">载入回放</button></div><p id="error" role="status"></p>');$('share').value=g.code(history);
    $('copy').onclick=async()=>{const text=$('share');text.select();try{await navigator.clipboard.writeText(text.value);$('error').textContent='棋谱已复制。';}catch{const ok=document.execCommand('copy');$('error').textContent=ok?'棋谱已复制。':'已选中棋谱，可用系统复制。';}};
    $('read').onclick=()=>{try{const moves=g.decode($('share').value);clearTimeout(timer);mode='local';$('mode').value='local';history=moves;seek(0);dialog.close();}catch(err){$('error').textContent=err.message;}};};
  document.addEventListener('keydown',e=>{if(dialog.open||$('study').open||e.altKey||e.ctrlKey||e.metaKey||['INPUT','SELECT','TEXTAREA'].includes(e.target.tagName))return;
    const c=e.key.toUpperCase();if(g.lamps.includes(c)){e.preventDefault();choose(c);if(!$('lamp'+c).disabled)$('lamp'+c).focus();}
    else if(c==='ENTER'&&!$('commit').disabled&&(e.target===document.body||e.target.classList.contains('lamp'))){e.preventDefault();$('commit').click();}});
  render();
})();
