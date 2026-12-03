document.querySelector('nav').addEventListener('click', event => {
  const tab = event.target.closest('[data-case]');
  if (!tab) return;
  document.querySelectorAll('[data-case]').forEach(b => b.setAttribute('aria-pressed', String(b === tab)));
  document.querySelectorAll('.panel').forEach(p => p.hidden = p.id !== tab.dataset.case);
});
const clocks = {mean:'地方平时', sun:'地方视时', rail:'铁路时'};
const names = {ready:'封件',gate:'发签',deadline:'截止'};
function short(value) {return value.slice(5).replace('-', '/');}
function add(parent, tag, text) {
  const el = document.createElement(tag);
  el.textContent = text; parent.appendChild(el); return el;
}
function correction(v) {
  if (v.clock === 'rail') return '沿用铁路原票读数';
  let text = '减去经度项 '+v.offset+' 分';
  if (v.equation.length) text += '，再减均时差 '+v.equation.join('/')+' 分，并计入口供误差';
  return text;
}
document.querySelectorAll('.panel').forEach(panel => {
  const proof = proofs[panel.id];
  const audit = panel.querySelector('.audit-form');
  const item = proof.evidence[audit.dataset.role];
  const auditOut = audit.querySelector('output');
  const route = panel.querySelector('.route-form');
  const result = route.querySelector('output');
  const save = route.querySelector('.save-ticket');
  let signedAudit = false;
  let ticket = '';

  function clearTicket() {
    result.replaceChildren();
    save.hidden = true;
    ticket = '';
  }
  function turnWheel() {
    const offset = Number(audit.elements.offset.value) || 0;
    audit.querySelector('.local-ring').setAttribute('transform','rotate('+(-6*offset)+' 55 55)');
    audit.querySelector('.reading-ray').setAttribute('transform','rotate('+(6*(Number(audit.dataset.minute)-offset))+' 55 55)');
  }
  function invalidateAudit() {
    signedAudit = false;
    auditOut.replaceChildren();
    clearTicket();
    turnWheel();
  }
  for (const event of ['change','input']) {
    route.addEventListener(event,clearTicket);
    audit.addEventListener(event,invalidateAudit);
  }
  turnWheel();

  audit.addEventListener('submit', event => {
    event.preventDefault();
    invalidateAudit();
    const f = new FormData(audit);
    if (f.get('clock') !== item.clock) {
      add(auditOut,'strong','再辨认原票的钟源。');
      add(auditOut,'p','回到原话，找出读数来自站钟、本镇平时挂钟，还是日影。');
      return;
    }
    const first = short(item.rail[0]), last = short(item.rail[item.rail.length-1]);
    const correctOffsets = item.equation.length ? item.equation.map(e => item.offset + e) : [item.offset];
    if (!correctOffsets.includes(Number(f.get('offset')))) {
      add(auditOut,'strong','再核对内圈的方向和偏移。');
      add(auditOut,'p',item.clock==='sun'?'按观测站地方平时日期取均时差，加到本站经度项。':item.clock==='rail'?'铁路原票在两圈 00 相对时直接读数。':'经度向东为正。当地经度每比母钟向西一度，地方平时便晚四分钟。');
      return;
    }
    if (f.get('firstTime').trim() !== first || (f.has('last') && f.get('last').trim() !== last)) {
      add(auditOut,'strong','再核对铁路时与日历。');
      add(auditOut,'p',f.has('last')?'先反算中央读数，再分别减、加原票误差，填写两个端点。':'在地方读数上减去总偏移，同时检查时、分和日历进位。');
      return;
    }
    signedAudit = true;
    add(auditOut,'strong','校时记录已核准');
    add(auditOut,'p',clocks[item.clock]+' '+short(item.read)+'，总偏移 '+f.get('offset')+' 分，铁路时 '+first+(first===last?'':' 至 '+last)+'。');
  });

  route.addEventListener('submit', e => {
    e.preventDefault();
    clearTicket();
    if (!signedAudit) {
      add(result,'strong','请先核对本案原票');
      const jump=add(result,'button','去校时工作台'); jump.type='button';
      jump.addEventListener('click',()=>audit.elements.clock.focus());
      return;
    }
    const fields = new FormData(route);
    const r = proof.routes.find(r => r.pair[0] === fields.get('first') && r.pair[1] === fields.get('second'));
    if (!r) return;
    if (fields.get('arrival').trim() !== short(r.timeline[1])) {
      add(result,'h4','先复核枫埠的到达记录');
      add(result,'p',r.pair[0]+' 的铁路发车时间是 '+short(r.timeline[0])+'。加上行车簿中的历时，月份、日、时和分都写两位。');
      return;
    }
    add(result,'h4',r.pair.join(' → ')+'　'+r.grade);
    add(result,'p','可交付 '+r.success+' / '+r.worlds+' 种允许的读数。余量为零时恰好赶上。');
    const receipt = proof.evidence.ready;
    add(result,'p','封件原票　'+short(receipt.read)+'（'+clocks[receipt.clock]+'） → 铁路 '+receipt.rail.map(short).join('、')+'，步行 '+proof.walk+' 分 → 站台 '+proof.platform_ready.map(short).join('、')+'。');
    add(result,'p','发车、换乘抵达、接车发车与交付（铁路时）');
    add(result,'p',r.timeline.map(short).join(' → '));
    const list = add(result,'ul','');
    Object.entries(r.margins).forEach(([k,[low,high]])=>add(list,'li',k+'余量　'+(low===high?low:low+' 至 '+high)+' 分'));
    const ticketSummary = result.innerText;
    const steps = add(result,'details','');
    add(steps,'summary','展开票据校正过程');
    const reasons = Object.entries(proof.evidence).map(([key,v])=>names[key]+'　'+clocks[v.clock]+' '+short(v.read)+'。'+correction(v)+'。铁路读数：'+v.rail.map(short).join('、')+'。');
    reasons.forEach(s=>add(steps,'p',s));
    ticket = ['雾湾铁路 · '+panel.querySelector('h2').textContent,
      auditOut.innerText,ticketSummary,...reasons].join('\n\n');
    save.hidden = false;
  });
  save.addEventListener('click',()=>{
    if (!ticket) return;
    const url=URL.createObjectURL(new Blob([ticket+'\n'],{type:'text/plain;charset=utf-8'}));
    const link=document.createElement('a'); link.href=url; link.download='雾湾铁路-'+panel.id+'-回执.txt';
    link.click(); setTimeout(()=>URL.revokeObjectURL(url),1000);
  });
  route.querySelector('.reset-case').addEventListener('click',()=>{
    audit.reset(); route.reset(); invalidateAudit();
    audit.elements.clock.focus();
  });
});
