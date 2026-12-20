'use strict';
const L = window.Locker;
const Proof = window.LockerProof;
const $ = id => document.getElementById(id);
const saveKey = 'dialect-locker-v1';
const choices = ['*','a','i','u','iu'];
const normalStage = ['condition','roots','witness','refine','seal','proof','done'];
const initial = () => ({stage:'condition', choice:null, selected:[], opened:[], evidence:[], archived:false, word:''});
const lastFileKey = saveKey + ':file';
const caseKey = id => saveKey + ':case:' + id;
function readStored(key) {
  try { return JSON.parse(localStorage.getItem(key)); } catch { return null; }
}
function writeStored(key, value) {
  try { localStorage.setItem(key, JSON.stringify(value)); return true; } catch { return false; }
}
const legacy = readStored(saveKey);
const lastFile = readStored(lastFileKey) ?? legacy?.file;
const book = {file:L.cases.some(f=>f.id===lastFile)?lastFile:'key', pages:{}};
const unsaved = new Set();
let notice = null;

function restoreCase(f) {
  // Quota or privacy settings may leave the newest draft only in this tab.
  if (unsaved.has(f.id)) return;
  const p = readStored(caseKey(f.id)) ?? legacy?.pages?.[f.id];
  if (!p || !normalStage.includes(p.stage)) return;
  const opened = [...new Set((Array.isArray(p.opened)?p.opened:[]).filter(i => Number.isInteger(i) && f.witnesses?.[i]))];
  if ((p.stage === 'witness' || p.stage === 'refine') && !f.witnesses) return;
  if (p.stage !== 'condition' && p.choice !== f.rules[1][2]) return;
  if (['seal','proof','done','refine'].includes(p.stage) && L.guesses(f,opened).length !== 1) return;
  book.pages[f.id] = {stage:p.stage, choice:choices.includes(p.choice)?p.choice:null,
    selected:L.allRoots(f).filter(r => Array.isArray(p.selected) && p.selected.includes(r)),
    opened, evidence:Proof.build(f,opened).cards.map(c=>c.id).filter(id=>Array.isArray(p.evidence)&&p.evidence.includes(id)),
    archived:p.stage==='done'||(p.stage==='proof'&&p.archived===true), word:typeof p.word === 'string'?p.word.slice(0,16):''};
}
L.cases.forEach(restoreCase);
function save() {
  if (writeStored(caseKey(book.file), book.pages[book.file])) unsaved.delete(book.file);
  else unsaved.add(book.file);
}
const file = () => L.cases.find(f => f.id === book.file);
const page = () => book.pages[book.file] ??= initial();
const esc = v => String(v).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const mono = w => '<b class="mono">'+esc(w)+'</b>';
const starred = root => mono('*'+root);
function tag(label, value, sealed = false) {
  return '<div class="port'+(sealed?' sealed':'')+'"><small>'+label+'</small><strong>'+value+'</strong></div>';
}
function fullRule(rule) {return mono(rule[0]+' → '+rule[1])+' · '+L.conditions[rule[2]];}
function ledgerQuestion(f, p) {
  if (p.stage === 'condition') return '找出芦汊 '+mono(f.rules[1][0]+' → '+f.rules[1][1])+' 的变读条件。';
  if (['roots','refine'].includes(p.stage)) return '比较两张词牌，哪些祖形能保留？';
  if (p.stage === 'witness') return '哪张补证能区分两个祖形？';
  if (p.stage === 'seal') return '用盐湾的条件预测封签。';
  if (p.stage === 'proof') return '哪些证据足以重现登记条件和祖形？';
  return '核对三埠词牌与归档祖形。';
}
function renderArchiveStatus() {
  for (const button of $('files').children) {
    const archived = book.pages[button.dataset.file]?.archived;
    const badge = button.querySelector('em');
    if (archived && !badge) button.insertAdjacentHTML('beforeend','<em aria-label="已结案">✓</em>');
    else if (!archived) badge?.remove();
  }
  $('progress').textContent = '已归档 '+L.cases.filter(c=>book.pages[c.id]?.archived).length+' / 3';
}
window.addEventListener('storage', ({key}) => {
  const other = L.cases.find(f=>f.id!==book.file && key===caseKey(f.id));
  if (!other) return;
  const wasArchived = Boolean(book.pages[other.id]?.archived);
  restoreCase(other);
  if (wasArchived !== Boolean(book.pages[other.id]?.archived)) renderArchiveStatus();
});
function renderStatic() {
  const f = file(), p = page();
  $('files').innerHTML = L.cases.map(c => '<button data-file="'+c.id+'" aria-current="'+(c.id===f.id?'page':'false')+'"><i>'+c.number+'</i><span>'+c.name+'</span></button>').join('');
  $('hero').innerHTML = '<div class="specimen"><div class="hero-copy"><div class="hero-meta"><span>失物档案 / '+f.number+'</span><i></i>'+f.group+'</div><h1>'+f.name+'</h1><p>'+f.detail+'</p></div><figure><img alt="'+f.name+'物证描图" src="art/'+f.id+'.svg"><figcaption>'+f.material+' <span>／</span> '+f.location+'</figcaption></figure></div>';
  $('ledger').innerHTML = '<div class="section-kicker">FIELD REGISTER</div><div class="heading-line"><h2>三埠对音簿</h2><span>同源词 '+f.rows.length+' 组</span></div><div class="ledger-note"><p>'+ledgerQuestion(f,p)+'</p><small>'+f.item+'词牌 · 北埠 '+mono(f.seen[0])+' ／ 芦汊 '+mono(f.seen[1])+'</small></div>'+
  '<div class="ledger-table"><table><thead><tr><th scope="col">失物</th><th scope="col" class="comparison">旧标签</th>'+L.ports.map((port,i)=>'<th scope="col" class="'+(i===1?'comparison':'')+'">'+port+'</th>').join('')+'</tr></thead><tbody>'+
  f.rows.map(([name,root,observed])=>'<tr><th scope="row">'+name+'</th><td class="old">*'+root+'</td>'+observed.map((x,i)=>'<td class="'+(i===1?'reed':'')+'">'+x+'</td>').join('')+'</tr>').join('')+
  '</tbody></table></div><div class="rulebook"><h3>寄存所已核实的变读</h3><div><span>北埠</span>'+fullRule(f.rules[0])+'</div><div><span>盐湾</span>'+fullRule(f.rules[2])+'</div><p>* 标记祖形。只变首声母；其他音保持原样。</p></div><a class="mobile-link" href="#work">去填鉴定单 ↓</a>';
  renderArchiveStatus();
}
const stepIndex = stage => stage==='condition'?0:['roots','witness','refine'].includes(stage)?1:stage==='seal'?2:3;
function stageNav(stage) {
  return '<ol class="steps" aria-label="鉴定进度">'+['定条件','寻祖形','验封签','选证据'].map((x,i)=>{
    const s=stepIndex(stage), done=stage==='done'||i<s;
    return '<li class="'+(done?'complete':i===s?'current':'')+'" '+(i===s && stage!=='done'?'aria-current="step"':'')+'><b>'+(done?'✓':i+1)+'</b>'+x+'</li>';
  }).join('')+'</ol>';
}
function action(text, name) {return '<button type="button" class="primary" data-act="'+name+'">'+text+' <span aria-hidden="true">→</span></button>';}
function option(text, data, chosen) {
  return '<button type="button" class="option" '+data+' aria-pressed="'+chosen+'"><i aria-hidden="true">'+(chosen?'✓':'')+'</i>'+text+'</button>';
}
function pickedCards(f,p) {
  if (!f.witnesses || !p.opened.length) return '';
  return '<div class="used"><h4>已拆补证</h4>'+p.opened.map(i=>{
    const w=f.witnesses[i], roots=L.allRoots(f);
    const outputs=roots.map(root=>L.fromWitness(f,root,w));
    const split=new Set(outputs).size > 1;
    const trials=roots.map((root,j)=>'*'+root+' → '+(split?'<b><u>'+outputs[j][0]+'</u>'+outputs[j].slice(1)+'</b>':outputs[j])).join('　/　');
    return '<div class="opened-card '+(split?'diagnostic':'')+'"><strong>'+w.name+'　'+mono(w.observed)+'</strong><small>'+trials+'</small>'+
      (split?'<span class="split-note">两种预测的声母在此分开</span>':'')+'</div>';
  }).join('')+'</div>';
}
function hypothesisText(h) {
  return '芦汊'+L.conditions[h.condition]+'变读，祖形 *'+h.root;
}
function proofSheet(f,p) {
  const problem=Proof.build(f,p.opened);
  const target=problem.hypotheses.filter((h,i)=>problem.target&(1<<i));
  const groups=[...new Set(problem.cards.map(c=>c.group))];
  const roster=groups.map(group=>'<fieldset class="proof-group"><legend>'+group+'</legend><div>'+
    problem.cards.filter(c=>c.group===group).map(c=>option('<span>'+c.label+'<small>'+c.record+'</small></span>','data-evidence="'+c.id+'"',p.evidence.includes(c.id))).join('')+'</div></fieldset>').join('');
  return '<h3>装订最小证据页</h3><p>让下一位登记员从五个条件、两个祖形重新判断。选择张数最少的记录，保留与全卷相同的全部解释。</p>'+
    '<div class="proof-target"><strong>要复得的结论</strong><span>芦汊'+L.conditions[target[0].condition]+'变读；'+target.map(h=>'*'+h.root).join('、')+'</span></div>'+
    '<p class="proof-note">北埠与盐湾规则、声母表和旧签残韵仍有效。盐湾封签只供验词，不入证据页。</p>'+
    '<details class="space"><summary>展开五个条件与两个祖形</summary><p>'+choices.map(c=>L.conditions[c]).join(' ／ ')+'</p><p>'+L.allRoots(f).map(starred).join(' ／ ')+'</p></details>'+
    roster+'<div class="proof-count">已选 '+p.evidence.length+' 张</div>'+feedback()+action('复核并装订','certify');
}
function proofReceipt(f,p) {
  const result=Proof.assess(Proof.build(f,p.opened),p.evidence);
  if (!result.optimal) return action('补装最小证据页','append');
  return '<div class="proof-receipt"><h4>最小充分证据 · '+result.minimum+' 张</h4>'+
    '<p>'+result.selected.map(c=>c.label+' '+mono(c.record)).join(' ／ ')+'</p>'+
    '<details><summary>逐张撤证复核</summary>'+result.deletions.map(({card,alternatives})=>
    '<p>取走<strong>'+card.label+'</strong>，另有 '+alternatives.length+' 个解释成立，例如 '+hypothesisText(alternatives[0])+'。</p>').join('')+
    '</details></div>';
}
function feedback() {
  return notice?'<div class="feedback '+(notice.good?'good':'')+'" role="status">'+esc(notice.text)+'</div>':'<div role="status" class="empty-feedback"></div>';
}
function renderWork() {
  const f = file(), p = page();
  let contents = '';
  if (p.stage === 'condition') {
    contents = '<h3>芦汊何时变读？</h3><p>对照三埠词簿，找出芦汊声母 '+mono(f.rules[1][0]+' → '+f.rules[1][1])+' 的条件。</p><div class="options">'+
      choices.map(c=>option(L.conditions[c],'data-choice="'+c+'"',p.choice===c)).join('')+'</div>'+feedback()+action('核对条件','rule');
  } else if (['roots','refine'].includes(p.stage)) {
    contents = '<h3>'+(p.stage==='refine'?'据补证重选祖形':'哪些祖形仍然成立？')+'</h3><p>旧签只剩韵部 '+mono('–'+f.rime)+'。勾出能解释全部可见记录的每一种祖形。</p><div class="options roots">'+
      L.allRoots(f).map(r=>option(starred(r),'data-root="'+r+'"',p.selected.includes(r))).join('')+'</div>'+pickedCards(f,p)+feedback()+action('登记候选','roots');
  } else if (p.stage === 'witness') {
    contents = '<h3>拆哪一份补证？</h3><p>两种祖形在盐湾预测不同。古代工坊把梭芯名定为「骨梭的祖声母 + '+mono('an')+'」，各地再按本埠规则变读。抄本记的是骨梭本名。</p>'+
    '<div class="slips">'+f.witnesses.map((c,i)=>'<button data-witness="'+i+'" '+(p.opened.includes(i)?'disabled':'')+'><span>'+c.name+'</span><small>'+(p.opened.includes(i)?'已拆':'拆阅 ↗')+'</small></button>').join('')+'</div>'+pickedCards(f,p)+feedback();
  } else if (p.stage === 'seal') {
    contents = '<h3>预测盐湾词牌</h3><p>已登记 '+L.candidates(f,p.opened).map(starred).join('、')+'。按盐湾规则写出整词，交卷后比对封签。</p>'+
    '<form id="prediction"><label for="word">盐湾读音</label><input type="text" id="word" name="word" value="'+esc(p.word)+'" maxlength="16" autocomplete="off" autocapitalize="none" spellcheck="false" placeholder="输入拉丁字母">'+feedback()+'<button class="primary">开封验词 <span aria-hidden="true">→</span></button></form>';
  } else if (p.stage === 'proof') {
    contents=proofSheet(f,p);
  } else {
    contents='<div class="receipt"><span class="stamp">已归档</span><h3>失物归还凭据</h3><p>'+f.ending+'</p></div><div class="derivations"><table aria-label="登记祖形在三埠的预测"><thead><tr><th>祖形</th>'+L.ports.map(port=>'<th>'+port+'</th>').join('')+'</tr></thead><tbody>'+L.candidates(f,p.opened).map(root=>'<tr><th>'+starred(root)+'</th>'+L.rowForms(f,root).map(surface=>'<td>'+surface+'</td>').join('')+'</tr>').join('')+'</tbody></table><details><summary>逐埠推演理由</summary>'+L.candidates(f,p.opened).map(root=>'<h4>'+starred(root)+'</h4>'+L.ports.map((port,i)=>'<p>'+port+' · '+L.explanation(f,root,i)+'</p>').join('')).join('')+'</details>' +'</div>'+proofReceipt(f,p)+pickedCards(f,p)+action(f.number==='03'?'返回首卷':'办理下一卷','next')+'<button class="restart" data-act="reset">重办本卷</button>';
  }
  $('work').innerHTML = '<div class="work-head"><div class="section-kicker">EXAMINATION SLIP</div><div class="heading-line"><h2 id="work-heading">失物鉴定单</h2><span class="ref">'+f.register+'</span></div></div>'+
    '<div class="tags">'+tag('北埠词牌',f.seen[0])+tag('芦汊词牌',f.seen[1])+tag('盐湾词牌',['proof','done'].includes(p.stage)?f.seal:'待开封',!['proof','done'].includes(p.stage))+'</div>'+stageNav(p.stage)+
    (p.stage!=='condition'&&p.stage!=='done'?'<div class="known">芦汊 '+fullRule(f.rules[1])+'</div>':'')+'<div class="task">'+contents+'</div><a class="mobile-link" href="#ledger">↑ 返回对音簿</a>';
}
function render() {renderStatic(); renderWork();}
function respond(message, good = false, focus = null) {
  notice = message?{text:message,good}:null;
  save(); render();
  if (focus) $(focus).focus({preventScroll:true});
}
function changeFile(id) {
  if (book.file === id) return;
  book.file=id; notice=null;
  writeStored(lastFileKey,id);
  L.cases.forEach(restoreCase);
  render();
  document.querySelector('[data-file="'+id+'"]').focus({preventScroll:true});
  window.scrollTo({top:0,behavior:'instant'});
}
$('files').addEventListener('click',e=>{const b=e.target.closest('[data-file]');if (b) changeFile(b.dataset.file);});
$('work').addEventListener('click',e=>{
  const b=e.target.closest('button'); if (!b) return;
  const f=file(), p=page();
  if (b.dataset.choice) {
    p.choice=b.dataset.choice; notice=null; save(); renderWork();
    document.querySelector('[data-choice="'+p.choice+'"]').focus({preventScroll:true}); return;
  }
  if (b.dataset.root) {
    const root=b.dataset.root;
    p.selected=p.selected.includes(root)?p.selected.filter(r=>r!==root):[...p.selected,root];
    notice=null; save(); renderWork();
    document.querySelector('[data-root="'+root+'"]').focus({preventScroll:true}); return;
  }
  if (b.dataset.evidence && p.stage==='proof') {
    const id=b.dataset.evidence;
    p.evidence=p.evidence.includes(id)?p.evidence.filter(x=>x!==id):[...p.evidence,id];
    notice=null;save();renderWork();
    document.querySelector('[data-evidence="'+id+'"]').focus({preventScroll:true});return;
  }
  if (b.dataset.act==='certify' && p.stage==='proof') {
    const result=Proof.assess(Proof.build(f,p.opened),p.evidence);
    if (!result.sufficient) return respond('证据不足。另有 '+result.alternatives.length+' 个解释也能通过所选记录，例如 '+hypothesisText(result.alternatives[0])+'。',false,'work');
    if (!result.optimal) {
      const extra=result.deletions.find(d=>!d.alternatives.length);
      const hint=extra?'去掉「'+extra.card.label+'」仍能保留同一结论。':'当前每张都有作用，换一种搭配可再减少张数。';
      return respond('证据充分，仍可缩短。已选 '+result.selected.length+' 张，最少 '+result.minimum+' 张。'+hint,false,'work');
    }
    p.stage='done';p.archived=true;return respond(null,true,'work');
  }
  if (b.dataset.act==='append' && p.stage==='done') {
    p.stage='proof';return respond(null,true,'work');
  }
  if (b.dataset.witness!==undefined && p.stage==='witness') {
    const i=Number(b.dataset.witness);
    if (!p.opened.includes(i)) p.opened.push(i);
    if (L.guesses(f,p.opened).length===1) {
      p.stage='refine';p.selected=[];
      respond(null,true,'work');
    } else respond('两种祖形都能推出这张记录；还需要另一份补证。',false,'work');
    return;
  }
  if (b.dataset.act==='rule' && p.stage==='condition') {
    if (!p.choice) return respond('先选一个变读条件。',false,'work');
    const ex=L.counterexample(f,p.choice);
    if (ex) return respond('反例 · '+ex.name+'（*'+ex.root+'）：按假设应为 '+ex.predicted+'，芦汊实录 '+ex.actual+'。',false,'work');
    p.stage='roots'; return respond('条件与八行实录都相容。',true,'work');
  }
  if (b.dataset.act==='roots' && ['roots','refine'].includes(p.stage)) {
    if (!p.selected.length) return respond('至少选择一个祖形。',false,'work');
    for (const r of p.selected) {
      const err=L.conflict(f,r,p.opened);
      if (err) return respond('*'+r+' 在'+err.where+'应读 '+err.predicted+'，词牌实录 '+err.observed+'。',false,'work');
    }
    if (p.selected.length!==L.candidates(f,p.opened).length)
      return respond('所选的祖形成立，还有一种也能解释全部已见记录。',false,'work');
    p.stage=L.guesses(f,p.opened).length>1?'witness':'seal';
    return respond(null,true,'work');
  }
  if (b.dataset.act==='next') return changeFile(L.cases[(L.cases.indexOf(f)+1)%L.cases.length].id);
  if (b.dataset.act==='reset' && p.stage==='done') {
    book.pages[book.file]=initial();respond('已换上空白鉴定单。',true,'work');
  }
});
$('work').addEventListener('input',e=>{if(e.target.id==='word'){page().word=e.target.value;save();}});
$('work').addEventListener('submit',e=>{
  e.preventDefault(); const f=file(),p=page();
  if (p.stage!=='seal') return;
  const raw=$('word').value.trim().toLowerCase();p.word=raw;
  if (!/^[a-z]+$/.test(raw)) return respond('用拉丁字母填写一个完整读音。',false,'word');
  if (raw!==f.seal) return respond('与封签不符。请用盐湾规则再推一次。',false,'word');
  p.stage='proof';p.evidence=[];respond(null,true,'work');
});
$('guide-open').addEventListener('click',()=>$('guide').showModal());
$('guide-close').addEventListener('click',()=>$('guide').close());
render();
