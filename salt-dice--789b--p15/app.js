'use strict';
(() => {
  const $=id=>document.getElementById(id);
  const key='salt-survey/v1';
  let game=Salt.initial('BRINE-17');
  let storageMessage='';
  try {
    const saved=localStorage.getItem(key);
    if(saved) game=Salt.restore(JSON.parse(saved));
  } catch { storageMessage='未能读取本地航记。可从「航记与设置」打开备份续航。'; }
  let playback=null;
  const state=()=>playback?playback.view:game;
  const prefix=n=>String(n).padStart(2,'0');
  const reason={bank:'主动封存',empty:'样袋耗尽，自动封存',fault:'地层塌陷'};
  function eventText(e) {
    const where='第 '+e.shift+' 班 · '+Salt.regions[e.zone].name+'　';
    if(e.action==='bank') return where+'封存 '+e.amount+' 份。';
    if(e.token===3) return where+(e.action==='sieve'?'筛料拦下塌陷，保住 '+e.prior+' 份，可继续。':'塌陷，损失 '+e.prior+' 份，本班结束。');
    return where+(e.action==='sieve'?'用筛取到':'取到')+Salt.types[e.token]+'，+'+Salt.gains[e.token]+' 份。';
  }
  function persist(){
    try{ localStorage.setItem(key,JSON.stringify(Salt.pack(game))); }
    catch { storageMessage='浏览器未能保存进度。请在「航记与设置」导出航记。'; }
  }
  function act(a){
    if(playback) return;
    Salt.step(game,a);persist();render();
    if(game.done) $('end').querySelector('button')?.focus();
  }
  function render(){
    const s=state(),m=Salt.modes[s.mode],r=Salt.regions[s.zone],bag=Salt.census(s),n=s.bags[s.zone].length;
    $('mission').textContent='在 '+m.shifts+' 个班次内封存 '+m.quota+' 份盐样。塌陷会带走本班未封存的收获。';
    $('score').textContent=s.bank;$('quota').textContent='/ '+m.quota+' 份';
    $('shift').textContent=s.done?'航程结束':'第 '+prefix(s.shift)+' / '+prefix(m.shifts)+' 班';
    $('lock').textContent=s.done?m.name+'难度':(s.locked?'已入场，本班固定勘探区':'选区后取样，首次取样锁定本班地区');
    $('regions').replaceChildren(...Salt.regions.map((region,i)=>{
      const b=document.createElement('button');const odds=Salt.outlook(s,i); b.innerHTML='<span class="zonecode">'+prefix(i+1)+'</span>'+'<span>'+region.name+'</span><small>'+(odds.n?'塌陷 '+odds.fault+'/'+odds.n:'袋空')+'</small>';
      b.setAttribute('aria-pressed',String(i===s.zone));b.disabled=!!playback || s.done || s.locked || !s.bags[i].length;
      b.onclick=()=>{if(i!==s.zone){act('z'+i);$('regions').children[i].focus();}};return b;
    }));
    $('board').hidden=s.done;
    if(!s.done){
      document.querySelector('figure').dataset.zone=s.zone;
      $('site').textContent=r.name;$('siteEn').textContent=r.en;$('plateId').textContent='PL. '+prefix(s.zone+1);
      drawPlate($('plate'),s.zone);
      $('risk').innerHTML=bag[3]+' / '+n+'<small>约 '+Number((100*bag[3]/n).toFixed(1))+'%</small>';
      $('bagbar').innerHTML=bag.flatMap((v,i)=>Array(v).fill('<i class="t'+i+'"></i>')).join('');
      $('bagdetail').innerHTML=bag.map((v,i)=>'<span>'+(i===3?'塌陷':'+'+Salt.gains[i]+' 份')+' ×'+v+'</span>').join('');
      $('load').innerHTML=s.load+' <small>份</small>';
      $('bank').textContent='封存 '+s.load+' 份';$('bank').disabled=!!playback || !s.load;
      $('draw').disabled=!!playback;
      $('sieve').textContent='用筛取样　·　余 '+s.sieves+' 包';$('sieve').disabled=!!playback || !s.sieves;
      const o=Salt.outlook(s);
      $('sieveHint').textContent=s.sieves?'本抽免塌陷损失。无论抽到什么都花 1 包，用后余 '+(s.sieves-1)+' 包，后续 '+(m.shifts-s.shift)+' 班不补给。':'筛料用尽，接下来的班次只能普通取样或封存。';
      const rows=[['立即封存',o.bank,'保留筛料'],['普通取样',o.draw,'遇塌陷本班结束'],['用筛取样',o.sieve,s.sieves?'花 1 包，遇塌陷可继续':'筛料用尽']];
      $('outlook').innerHTML=rows.map(([label,num,tip])=>'<div><b>'+label+'</b><span>'+(label==='用筛取样' && !s.sieves?'—':(num/o.n).toFixed(2)+' 份')+'</span><small>'+tip+'</small></div>').join('')+'<p>按剩余 '+o.n+' 枚逐枚等权计算，只看这次行动后的平均可保收获。封存确定入库；两种取样尚未入库。</p>';
    }
    $('end').hidden=!s.done;
    if(s.done){
      $('end').innerHTML='<div class="kicker">EXPEDITION CLOSED</div><h2>'+(s.bank>=m.quota?'合同达成':'合同未达标')+'</h2><p>已封存 '+s.bank+' 份，目标 '+m.quota+' 份。以下是各班交割。</p><ol>'+s.ledger.map(x=>'<li>'+Salt.regions[x.zone].name+' · '+reason[x.reason]+' · '+(x.lost?'损失 '+x.lost:'入库 '+x.kept)+' 份</li>').join('')+'</ol>';
      if(!playback){const replay=document.createElement('button');replay.textContent='逐步重放';replay.onclick=()=>startReplay(Salt.pack(game));$('end').append(replay);}
    }
    const last=s.events.at(-1),lastShift=s.ledger.at(-1);
    let note=last?eventText(last):'第一步：选一个勘探区，再取样。盐样一旦封存就安全。';
    if(last && lastShift?.reason==='empty' && last.shift===lastShift.shift) note+=' 样袋已空，自动封存 '+lastShift.kept+' 份。';
    $('notice').textContent=note; $('storage').textContent=storageMessage; $('storage').hidden=!storageMessage;
    $('entries').textContent=s.events.length+' 条';
    $('history').replaceChildren(...s.events.slice().reverse().map(e=>{const li=document.createElement('li');li.textContent=eventText(e);return li;}));
    $('stamp').textContent=m.name+' / '+s.seed;
    $('reviewNav').hidden=!playback;
    if(playback){
      $('progress').textContent='重放 '+playback.cursor+' / '+playback.data.actions.length;
      $('continueReplay').disabled=s.done;
      $('prev').disabled=!playback.cursor;$('next').disabled=playback.cursor===playback.data.actions.length;
    }
  }
  function startReplay(data) {
    Salt.restore(data);
    playback={data,view:Salt.initial(data.seed,data.mode),cursor:0};
    $('dialog').close(); render();$('next').focus();
  }
  function seek(delta){
    playback.cursor+=delta;
    playback.view=Salt.restore({...playback.data,actions:playback.data.actions.slice(0,playback.cursor)});
    render();
  }
  $('draw').onclick=()=>act('draw');$('bank').onclick=()=>act('bank');$('sieve').onclick=()=>act('sieve');
  const review=document.createElement('div');review.id='reviewNav';review.hidden=true;
  review.innerHTML='<strong id="progress"></strong><button id="prev">上一步</button><button id="next">下一步</button><button id="continueReplay">从此步续航</button><button id="exitReplay">返回航程</button>';
  $('regions').before(review);$('prev').onclick=()=>seek(-1);$('next').onclick=()=>seek(1);
  $('exitReplay').onclick=()=>{playback=null;render();$('settings').focus();};
  $('continueReplay').onclick=()=>{
    show('从此步续航','<p>将以重放的当前步骤开始操作，并替换此浏览器的当前航程。</p><button id="confirmResume" class="primary">替换进度并续航</button>');
    $('confirmResume').onclick=()=>{game=Salt.restore(Salt.pack(playback.view));playback=null;storageMessage='';persist();$('dialog').close();render();$('draw').focus();};
  };
  function show(title,content){
    $('dlgTitle').textContent=title;$('dlgBody').innerHTML=content;
    if(!$('dialog').open) $('dialog').showModal();
  }
  $('close').onclick=()=>$('dialog').close();
  $('rules').onclick=()=>show('勘探规则','<p><b>选区。</b>每班可到一个地区，第一次取样后锁定。同一区的样袋贯穿整次航程，抽走的样本不放回。</p><p><b>取样。</b>盐花值 1 份，晶簇值 3 份，盐核值 6 份。图版列出每类剩余枚数。分数是条件风险：剩余塌陷数除以袋中总数。</p><p><b>封存。</b>主动封存把本班收获永久入库，结束这一班。普通取样遇塌陷会失去本班全部收获，并结束本班。样袋耗尽时，存活的收获自动封存。</p><p><b>筛料。</b>在抽取前决定用筛，无论抽到什么都消耗一包。如果抽到塌陷，本班收获保留且可以继续。航程内不补给。</p><p><b>交割。</b>最后一班结束（或所有袋已空）后，以累计封存是否达到合同目标判定胜负。通过「航记与设置」可比较三个难度或重放航程。</p>');
  $('settings').onclick=()=>{
    show('航记与设置','<p>允许本地存储时自动保存。导出航记可在另一浏览器重放或从选定步骤续航。</p><button id="export">导出当前航记</button><button id="watch">重放当前航程</button><label for="file">打开航记以重放</label><input id="file" type="file" accept=".json,application/json"><p role="alert" id="dlgErr"></p><hr><label for="mode">新航程难度</label><select id="mode"></select><p id="modeDesc"></p><label for="seed">新航程种子（1–32 位英文、数字、- 或 _）</label><input id="seed" type="text" maxlength="32" spellcheck="false"><button id="fresh">生成种子</button><button id="restart" class="primary">替换进度并开航</button>');
    const mode=$('mode'),seed=$('seed');seed.value=game.seed;
    for(const [k,m] of Object.entries(Salt.modes)){const option=document.createElement('option');option.value=k;option.textContent=m.name;mode.append(option);}
    mode.value=game.mode;
    const describe=()=>{const m=Salt.modes[mode.value];$('modeDesc').textContent=m.shifts+' 个班次 · 目标 '+m.quota+' 份 · 筛料 '+m.sieves+' 包'+(m.extra?' · 每区多 1 枚塌陷':' · 标准地区样袋');};
    mode.onchange=describe;describe();
    $('fresh').onclick=()=>{const arr=new Uint32Array(1);crypto.getRandomValues(arr);seed.value='BRINE-'+arr[0].toString(36).toUpperCase();};
    $('restart').onclick=()=>{try{const next=Salt.initial(seed.value,mode.value);playback=null;game=next;storageMessage='';persist();$('dialog').close();$('log').open=false;render();}
      catch(e){$('dlgErr').textContent=e.message;seed.focus();}};
    $('export').onclick=()=>{
      const url=URL.createObjectURL(new Blob([JSON.stringify(Salt.pack(game),null,2)],{type:'application/json'}));
      const a=document.createElement('a');a.href=url;a.download=game.seed+'-'+game.mode+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
    };
    $('watch').onclick=()=>startReplay(Salt.pack(game));
    $('file').onchange=async e=>{
      const input=e.target,file=input.files[0];if(!file)return;
      $('dlgErr').textContent='';
      try{
        if(file.size>64000) throw Error('航记文件超过 64 KB');
        const content=await file.text();
        if(!input.isConnected || !$('dialog').open || input.files[0]!==file) return;
        startReplay(JSON.parse(content));
      }
      catch{if(input.isConnected && $('dialog').open && input.files[0]===file) $('dlgErr').textContent='航记格式或动作顺序无效，当前进度已保留。';}
    };
  };
  new ResizeObserver(()=>{if(!state().done) drawPlate($('plate'),state().zone);}).observe($('plate'));
  render();
})();
