import {compile, esc} from './lace.mjs';

export function gestures(step, word) {
  return Array.from(word,(op,i)=>{
    const before=step.history[i], after=step.history[i+1];
    const crossings=(op==='C'?[[1,2]]:[[1,0],[3,2]]).map(([upper,lower])=>({
      upper:before[upper], lower:before[lower]
    }));
    return {op,before,after,crossings};
  });
}
export function explain(gesture) {
  return gesture.crossings.map(({upper,lower})=>upper+' over '+lower).join(' · ');
}
export function handout(pattern, chosen='') {
  const model=compile(pattern);
  if(chosen && !model.paths.has(chosen)) throw Error('Unknown thread '+chosen);
  const list=items=>items.map(esc).join(' / ');
  const cards=model.steps.map((step,i)=>{
    const s=pattern.sites[i];
    const moves=gestures(step,s.stitch).map(g=>'<li><strong>'+(g.op==='C'?'Cross':'Twist')+'</strong> — '+esc(explain(g))+'<br><span>Left to right</span> '+list(g.after)+'</li>').join('');
    const pos=step.after.indexOf(chosen);
    const trace=chosen?'<p class="trace">'+esc(chosen)+(pos<0?' bypasses this site.':' leaves '+esc(s.id)+(pos<2?'.L':'.R')+' with '+esc(step.after[pos^1])+'.')+'</p>':'';
    return '<section data-site="'+esc(s.id)+'"><h2>'+step.n+' · '+esc(s.id)+' · '+s.stitch+'</h2><p><span>Incoming</span> '+esc(s.in[0])+' ('+list(step.before.slice(0,2))+') + '+esc(s.in[1])+' ('+list(step.before.slice(2))+')</p><ol>'+moves+'</ol><p><span>Place pin</span> '+s.x+', '+s.y+' mm · '+(s.pin==='middle'?'between pairs':s.pin+' turn')+'</p><p><span>Outlets</span> '+esc(s.id)+'.L ('+list(step.after.slice(0,2))+') · '+esc(s.id)+'.R ('+list(step.after.slice(2))+')</p>'+trace+'</section>';
  }).join('');
  return '<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+esc(pattern.name)+' · Bobbin lesson</title><style>@page{margin:15mm}*{box-sizing:border-box}body{font:15px/1.5 system-ui,sans-serif;color:#24392e;max-width:750px;margin:24px auto;padding:0 14px;overflow-wrap:anywhere}h1,h2{font-family:Georgia,serif}h2{margin:0 0 5px}section{padding:10px 0;border-top:1px solid #7d8b80;break-inside:avoid}p,ol{margin:5px 0}span{font-weight:bold}.trace{font-style:italic}@media print{body{font-size:10pt;max-width:none;padding:0;margin:0}h1{font-size:19pt}h2{font-size:14pt}}</style><h1>'+esc(pattern.name)+'</h1><p>'+model.steps.length+' working pins · read each row left to right as viewed on the pillow. C crosses the middle bobbins. T twists both pairs.</p>'+
    '<p><span>Hang</span> '+pattern.pairs.map((p,i)=>'H'+(i+1)+' / '+esc(p.id)+' ('+list(p.threads)+')').join(' · ')+'</p>'+
    (chosen?'<p><span>Follow '+esc(chosen)+'</span> from '+esc(model.paths.get(chosen).start)+' to '+esc(model.paths.get(chosen).out)+'.</p>':'')+cards+'</html>';
}
