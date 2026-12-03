'use strict';
const $ = id => document.getElementById(id);
const numbers = i => String(i+1).padStart(2,'0');
const books = Object.keys(W);
const storageKey = 'copyists-crossing-cfd2505b6a-solved-v1';
const caseKey = id => 'copyists-crossing-cfd2505b6a-case-v2:' + id;
const solved = new Set();
function importProgress() {
  let legacy = [];
  try { legacy = JSON.parse(localStorage.getItem(storageKey) || '[]'); } catch {}
  for (const {id} of CASES) {
    if (Array.isArray(legacy) && legacy.includes(id)) solved.add(id);
    try { if (localStorage.getItem(caseKey(id)) === '1') solved.add(id); } catch {}
  }
}
importProgress();
window.addEventListener('storage', event => {
  if (event.key === storageKey || CASES.some(c=>caseKey(c.id) === event.key)) {
    importProgress();
    showProgress();
  }
});
let current, draft, witness, locus, pins;
let activeCase = 0;
function showProgress() {
  $('progress').textContent='已结案 '+solved.size+' / 4';
  $('case').innerHTML=CASES.map((c,i)=>'<option value="'+i+'">'+c.number+' · '+c.title+(solved.has(c.id)?' ✓':'')+'</option>').join('');
  $('case').value=activeCase;
}
function openCase(i) {
  $('back-to-sign').hidden=true;$('inquiry').hidden=true;activeCase=i;current=CASES[i];draft={cp:'',dp:'',leaf:-1,donor:''};
  pins=new Set();locus=0;witness='C';
  $('title').textContent=current.title;
  $('story').textContent=current.story;
  $('catalog').textContent='案卷 '+current.number+'　/　'+current.place;
  $('cp').value='';$('dp').value='';$('leaf').value='-1';
  $('verdict').innerHTML='';$('pending').textContent='';
  $('hand').innerHTML='<b>卷边题记</b>　丙在 '+numbers(current.hand)+'「'+current.sites[current.hand][0]+'」亲笔自改，其余照抄。丁未自改，至多跨支借一整叶。';
  document.querySelector('.transcript').open=false;
  refreshForm();showEvidence();showProgress();
}
function showEvidence() {
  const table=$('table');
  let html='<caption class="sr">三叶六处异文，依次为祖甲乙丙丁</caption><thead><tr><th scope="col">叶 / 位点</th>'+books.map(w=>'<th scope="col">'+W[w]+'本</th>').join('')+'</tr></thead><tbody>';
  current.sites.forEach((site,i)=>{
    html+='<tr class="'+(pins.has(i)?'pinned':'')+'"><th scope="row" class="locus"><small>'+numbers(i)+'</small><em>'+site[0]+'</em></th>';
    books.forEach(w=>{
      const word=readings(current,w)[i], chosen=i===locus&&w===witness;
      html+='<td><button class="word '+(word!==readings(current,'O')[i]?'var':'')+'" data-w="'+w+'" data-i="'+i+'" aria-pressed="'+chosen+'" aria-label="'+LEAVES[Math.floor(i/2)]+numbers(i)+' '+W[w]+'本 '+word+'">'+word+'</button></td>';
    });
    html+='</tr>';
  });
  table.innerHTML=html+'</tbody>';
  const site=current.sites[locus],word=readings(current,witness)[locus];
  const a=current.rows.A[locus],b=current.rows.B[locus],o=current.rows.O[locus];
  const note = a===b&&a!==o?'甲乙分署独抄，二者在此各自改成同一读法。':a===b?'甲、乙在此都保留祖本读法，单凭这一处无法区分两支。':witness==='C'&&locus===current.hand?'丙本此处旁有自改题记，可在别处寻找其父本。':'按同一行切换手稿，可对照同一句中的异文。';
  $('reader').innerHTML='<div><b>'+W[witness]+'本　/　'+LEAVES[Math.floor(locus/2)]+' '+numbers(locus)+' · '+site[0]+'</b><button id="pin" aria-pressed="'+pins.has(locus)+'">'+(pins.has(locus)?'移出圈记 −':'圈记此处 ＋')+'</button></div><p>'+site[1].replace('·','<mark>'+word+'</mark>')+'</p><small>'+note+'</small>';
  $('pin').onclick=()=>{if(pins.has(locus)) pins.delete(locus);else pins.add(locus);showEvidence();$('pin').focus({preventScroll:true});};
  $('full-text').innerHTML='<strong>'+W[witness]+'本 · '+current.title+'</strong><p>'+current.sites.map((s,i)=>s[1].replace('·',readings(current,witness)[i])).join('')+'</p>';
  $('evidence-count').textContent='三叶六处　·　圈记 '+pins.size;
}
function focusEvidence(w,i,scroll=false){
  witness=w;locus=i;showEvidence();
  const selection=document.querySelector('[data-w="'+w+'"][data-i="'+i+'"]');
  selection.focus({preventScroll:true});
  if(scroll) selection.scrollIntoView({block:'center'});
}
$('table').addEventListener('click',e=>{const cell=e.target.closest('.word');if(cell)focusEvidence(cell.dataset.w,Number(cell.dataset.i));});
function diagram() {
  const n={O:[20,38],A:[94,18],B:[94,59],C:[180,30],D:[266,43]};
  function edge(a,b,color,dashed) {
    const [x,y]=n[a],[X,Y]=n[b];
    const m=(x+X)/2;
    const path=a==='A'&&b==='D'?'M'+(x+12)+','+y+' Q190,-9 '+(X-10)+','+(Y-7):
               a==='B'&&b==='D'?'M'+(x+12)+','+y+' Q193,86 '+(X-10)+','+(Y+7):
               'M'+(x+10)+','+y+' C'+m+','+y+' '+m+','+Y+' '+(X-10)+','+Y;
    return '<path d="'+path+'" fill="none" stroke="'+color+'" stroke-width="2" '+(dashed?'stroke-dasharray="3 3"':'')+'/>';
  }
  let lines=edge('O','A','#697f6f')+edge('O','B','#697f6f');
  if(draft.cp)lines+=edge(draft.cp,'C','#244c45');
  if(draft.dp)lines+=edge(draft.dp,'D','#244c45');
  if(draft.donor&&draft.leaf>=0)lines+=edge(draft.donor,'D','#a1482f',true);
  const dots=books.map(w=>{const [x,y]=n[w],known=!['C','D'].includes(w)||(w==='C'?draft.cp:draft.dp);return '<circle cx="'+x+'" cy="'+y+'" r="12" fill="'+(known?'#294b43':'#efeee3')+'" stroke="#718674" '+(known?'':'stroke-dasharray="3 2"')+'/><text x="'+x+'" y="'+(y+4.5)+'" text-anchor="middle" font-size="12" fill="'+(known?'#fff5dd':'#364c40')+'">'+W[w]+'</text>';}).join('');
  $('tree').innerHTML='<svg role="img" aria-label="左早右晚，祖本分至甲乙，丙的父本'+(W[draft.cp]||'待定')+'，丁的父本'+(W[draft.dp]||'待定')+'" viewBox="0 0 286 78">'+lines+dots+'</svg>';
}
function refreshForm(){
  $('source-label').hidden=draft.leaf<0;
  const allowed=draft.cp&&draft.dp?donors(draft.cp,draft.dp):[];
  if(!allowed.includes(draft.donor)||draft.leaf<0) draft.donor='';
  $('donor').innerHTML='<option value="">'+(allowed.length?'待选':'先定父本')+'</option>'+allowed.map(w=>'<option value="'+w+'">'+W[w]+'本</option>').join('');
  $('donor').value=draft.donor;$('donor').disabled=!allowed.length;
  diagram();
}
for(const id of ['cp','dp','leaf','donor']) $(id).onchange=e=>{
  $('back-to-sign').hidden=true;$('inquiry').hidden=true;draft[id]=id==='leaf'?Number(e.target.value):e.target.value;
  $('pending').textContent='';$('verdict').innerHTML='';refreshForm();
};
function submit(){
  if(!draft.cp||!draft.dp||draft.leaf>=0&&!draft.donor){
    const missing=!draft.cp?'cp':!draft.dp?'dp':'donor';
    $('pending').textContent={cp:'请先指定丙的父本。',dp:'请指定丁的父本。',donor:'请选择这片借叶的来源。'}[missing];$(missing).focus();return;
  }
  $('pending').textContent='';
  const faults=clashes(current,draft);
  if(faults.length){
    $('verdict').innerHTML='<h3>退回校勘 · '+faults.length+' 处相抵</h3><p>按所选谱系推演，以下读法与手稿相抵。点一条回到卷面。</p>'+faults.map(f=>'<button class="verdict-link fault" data-w="'+f.witness+'" data-i="'+f.site+'">'+W[f.witness]+'本 '+numbers(f.site)+' 应作「'+f.expected+'」，实作「'+f.seen+'」 ↗</button>').join('');
    document.querySelectorAll('.fault').forEach(b=>b.onclick=()=>focusEvidence(b.dataset.w,Number(b.dataset.i),true));
  } else {
    solved.add(current.id);try{localStorage.setItem(caseKey(current.id),'1');}catch{}
    importProgress();
    showProgress();
    const valid=solutions(current), other=valid.map(signature).filter(s=>s!==signature(draft));
    const remaining=CASES.findIndex(c=>!solved.has(c.id));
    $('verdict').innerHTML='<h3>准予归档 · '+(other.length?'四解并存':'谱系相合')+'</h3><b>'+signature(draft)+'</b><p>'+current.ending+'</p>'+
      (other.length?'<details><summary>另有 '+other.length+' 份同样相容的假说</summary><ul>'+other.map(s=>'<li>'+s+'</li>').join('')+'</ul></details><button id="investigate" class="verdict-link">附勘：用哪张签分辨两案？ ↗</button>':'<p>六处异文与题记共同排除了其余 29 个候选。</p>')+
      (remaining<0?'<p><b>四卷归架</b>　天色已白。最后一卷的几种来路并排留在目录里，柳津抄本馆开门了。</p>':'')+
      '<button class="verdict-link" id="retry">重审此卷 ↺</button>'+(remaining>=0?'<button class="verdict-link" id="next">翻到未结案卷 →</button>':'');
    if($('investigate')) $('investigate').onclick=()=>openInquiry(valid,draft);
    $('retry').onclick=()=>{openCase(activeCase);window.scrollTo(0,0);};
    if($('next'))$('next').onclick=()=>{openCase(remaining);window.scrollTo(0,0);};
  }
  $('verdict').focus();
}
$('submit').onclick=submit;$('case').onchange=e=>{openCase(Number(e.target.value));window.scrollTo(0,0);};
$('rules-button').onclick=()=>$('rules').showModal();$('close').onclick=()=>$('rules').close();
openCase(0);

function openInquiry(valid, filed) {
  const rivals = valid.filter(h => signature(h) !== signature(filed));
  $('back-to-sign').onclick=()=>{const selected=$('probe-leaves').querySelector('[aria-pressed=true]');(selected||$('inquiry-title')).focus();};
  $('inquiry').hidden=false;
  $('your-model').textContent=signature(filed);
  $('rival').innerHTML=rivals.map((h,i)=>'<option value="'+i+'">'+signature(h)+'</option>').join('');

  function comparePair() {
    const alternative=rivals[Number($('rival').value)];
    const differences=[];
    if(filed.dp!==alternative.dp) differences.push('丁本的主抄底本');
    if(filed.leaf!==alternative.leaf) differences.push('借叶位置');
    if(filed.donor!==alternative.donor) differences.push('借抄来源');
    $('difference').textContent='两案都符合六处现存文字。分歧在'+differences.join('、')+'。';
    $('probe-result').replaceChildren();
    $('probe-leaves').innerHTML=LEAVES.map((leaf,i)=>'<button type="button" aria-pressed="false" data-leaf="'+i+'">'+leaf+' <small>'+numbers(i*2)+'–'+numbers(i*2+1)+'</small></button>').join('');
    const buttons=[...$('probe-leaves').querySelectorAll('button')];
    buttons.forEach((button,leaf)=>button.onclick=()=>{
      buttons.forEach(b=>b.setAttribute('aria-pressed',String(b===button)));
      const sources=[sourceForLeaf(filed,leaf),sourceForLeaf(alternative,leaf)];
      const distinct=sources[0]!==sources[1];
      const words=readings(current,'D').slice(leaf*2,leaf*2+2).join(' / ');
      $('probe-result').innerHTML='<h3>'+LEAVES[leaf]+'签 · '+(distinct?'可以分辨这两案':'两案预测相同')+'</h3><p>丁本实见「'+words+'」。点来源中的字词回看相同的原句。</p><div id="predictions"></div><label for="receipt">假如新签记载来源为</label> <select id="receipt"><option value="">请选择</option>'+['A','B','C'].map(w=>'<option value="'+w+'">'+W[w]+'本</option>').join('')+'</select><p id="filtered" aria-live="polite"></p>';
      const predictions=$('predictions');
      for(const [i,w] of sources.entries()) {
        const group=document.createElement('div');
        const title=document.createElement('b');
        title.textContent=(i===0?'归档案':'对照案')+'推定 '+W[w]+'本';
        group.append(title);
        for(const site of [leaf*2,leaf*2+1]){
          const link=document.createElement('button');
          link.className='verdict-link';
          link.textContent=numbers(site)+' '+readings(current,w)[site]+' ↗';
          link.setAttribute('aria-label','回读'+W[w]+'本'+numbers(site)+' '+readings(current,w)[site]);
          link.onclick=()=>{focusEvidence(w,site,true);$('back-to-sign').hidden=false;};
          group.append(link);
        }
        predictions.append(group);
      }
      $('receipt').onchange=()=>{
        const w=$('receipt').value;
        const survivors=filterByReceipt(valid,leaf,w);
        $('filtered').textContent=w?'若'+LEAVES[leaf]+'签作「'+W[w]+'本」，四案中仍成立 '+survivors.length+' 案。'+
          (survivors.length?survivors.map(signature).join('；')+'。':'这会推翻全部四案，须重查交接记录与案规。'):'';
      };
    });
  }
  $('rival').onchange=comparePair;
  comparePair();
  $('inquiry-title').focus();
  $('inquiry').scrollIntoView({block:'start'});
}
