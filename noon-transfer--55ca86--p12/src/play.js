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
document.querySelectorAll('form').forEach(form => {
  const clearTicket = () => form.querySelector('output').replaceChildren();
  form.addEventListener('input', clearTicket);
  form.addEventListener('change', clearTicket);
  form.addEventListener('submit', e => {
    e.preventDefault();
    const fields = new FormData(form), dest = form.querySelector('output');
    dest.replaceChildren();
    const proof = proofs[form.dataset.id];
    const r = proof.routes.find(r => r.pair[0] === fields.get('first') && r.pair[1] === fields.get('second'));
    if (!r) return;
    const arrived = fields.get('arrival').trim();
    const correct = arrived === short(r.timeline[1]);
    if (!correct) {
      add(dest,'h4','先复核枫埠的到达记录');
      add(dest,'p',r.pair[0]+' 的铁路发车时间是 '+short(r.timeline[0])+'。把行车簿中的历时加在这个时刻上，月份、日、时和分都写两位。');
      return;
    }
    add(dest,'h4',r.pair.join(' → ')+'　'+r.grade);
    add(dest,'p','可交付 '+r.success+' / '+r.worlds+' 种允许的读数。余量为零时恰好赶上。');
    const receipt = proof.evidence.ready;
    add(dest,'p','封件原票　'+short(receipt.read)+'（'+clocks[receipt.clock]+'） → 铁路 '+receipt.rail.map(short).join('、')+'，步行 '+proof.walk+' 分 → 站台 '+proof.platform_ready.map(short).join('、')+'。');
    add(dest,'p','发车、换乘抵达、接车发车与交付（铁路时）');
    add(dest,'p',r.timeline.map(short).join(' → '));
    const list = add(dest,'ul','');
    Object.entries(r.margins).forEach(([k,[low,high]])=>add(list,'li',k+'余量　'+(low===high?low:low+' 至 '+high)+' 分'));
    const steps = document.createElement('details'); dest.appendChild(steps);
    add(steps,'summary','展开票据校正过程');
    Object.entries(proof.evidence).forEach(([key,v])=>{
      const correction = v.clock === 'rail' ? '沿用铁路原票读数' : '减去经度项 '+v.offset+' 分'+(v.equation.length?'，再减均时差 '+v.equation.join('/')+' 分，并计入口供误差':'');
      add(steps,'p',names[key]+'　'+clocks[v.clock]+' '+short(v.read)+'。'+correction+'。铁路读数：'+v.rail.map(short).join('、')+'。');
    });
  });
});
