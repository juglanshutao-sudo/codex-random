'use strict';
const Paper = (() => {
  const loom = typeof module === 'undefined' ? LOOM : require('./engine');
  const draft = typeof module === 'undefined' ? Draft : require('./draft');
  const {esc} = draft;
  function ribbon(p, rows) {
    const w=p.cards.length*12,h=rows.length*11;
    const defs=p.palette.map((y,i)=>[1,-1].map(dir=>{
      const id='y'+i+(dir===1?'f':'b');
      return '<pattern id="'+id+'" width="12" height="11" patternUnits="userSpaceOnUse"><g transform="'+(dir===1?'':'translate(12) scale(-1 1)')+'"><rect width="12" height="11" fill="'+y.hex+'"/><path d="M-1 11 Q2 2 11 -1 M5 14 Q9 4 15 4" fill="none" stroke="#211e22" opacity=".37" stroke-width="2.6"/><path d="M0 11 Q4 2 12 0 M3 11 Q7 3 12 2" fill="none" stroke="#fff5da" opacity=".39" stroke-width="1.1"/><path d="M0 11 Q7 3 12 1" fill="none" stroke="#fff7da" opacity=".17" stroke-width=".7"/></g></pattern>';
    }).join('')).join('');
    const stitches=rows.map((row,r)=>row.map((s,c)=>'<rect data-pick="'+(r+1)+'" data-card="'+(c+1)+'" data-hole="'+s.hole+'" x="'+c*12+'" y="'+(rows.length-r-1)*11+'" width="12" height="11" fill="url(#y'+s.color+(s.slant==='/'?'f':'b')+')"/>').join('')).join('');
    return '<svg id="ribbon" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 '+w+' '+h+'" role="img" aria-label="织带正面，第一梭在底部"><defs>'+defs+'</defs>'+stitches+'</svg>';
  }
  function sheet(p) {
    const once=loom.simulate(p), twice=loom.simulate(p,2);
    const color = i => '<span class="color" style="background:'+p.palette[i].hex+'"></span>'+esc(p.palette[i].name)+' <code>'+p.palette[i].hex+'</code>';
    const cards=p.cards.map((c,i)=>'<tr><th>'+ (i+1)+'</th>'+c.holes.map(h=>'<td>'+color(h)+'</td>').join('')+'<td>'+c.thread+'</td><td>'+loom.labels[c.start]+'</td></tr>').join('');
    const turns=p.picks.map((t,i)=>'<tr><th>'+(i+1)+'</th><td>'+draft.groupText(t)+'</td><td>'+once.rows[i].map((s,j)=>s.reverse?j+1:null).filter(Boolean).join(', ')+'</td><td>'+once.rows[i].map(s=>s.hole).join(' ')+'</td></tr>').join('');
    const twist=p.cards.map((c,i)=>'<tr><th>'+(i+1)+'</th><td>'+once.end[i].twist+'</td><td>'+once.peaks[i]+'</td><td>'+twice.end[i].twist+'</td><td>'+twice.peaks[i]+'</td><td>'+loom.labels[once.end[i].phase]+'</td></tr>').join('');
    const join=p.cards.map((_,i)=>p.picks.at(-1)[i]!==p.picks[0][i]?i+1:0).filter(Boolean);
    return '<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+esc(p.name)+' · 织带操作谱</title><style>body{max-width:950px;margin:30px auto;padding:0 18px;color:#272a24;font:15px/1.55 system-ui}h1,h2{font-family:serif}table{width:100%;border-collapse:collapse;margin-bottom:24px}th,td{border-bottom:1px solid #aaa;padding:5px;text-align:left;overflow-wrap:anywhere}tr{break-inside:avoid}.color{display:inline-block;width:1em;height:1em;border:1px solid #666;margin-right:5px}code{font-size:11px}.wrap{overflow:auto}#ribbon{display:block;max-width:100%;height:260px}thead{display:table-header-group}@media print{body{margin:0;font-size:10pt}.wrap{overflow:visible}h2{break-after:avoid}svg,.color{-webkit-print-color-adjust:exact;print-color-adjust:exact}}</style><h1>'+esc(p.name)+'</h1><p>四孔经纬 · '+p.cards.length+' 卡 / '+p.picks.length+' 梭一轮 / '+p.cards.length*4+' 根经线</p><h2>摆卡与观察方位</h2><p>'+draft.convention+'</p><h2>穿线与近上起孔</h2><div class="wrap"><table><thead><tr><th>卡</th><th>A</th><th>B</th><th>C</th><th>D</th><th>穿向</th><th>起孔</th></tr></thead><tbody>'+cards+'</tbody></table></div><h2>一轮逐梭操作</h2><p>按梭号递增执行，所有卡转完后过纬。首轮第一梭尚无前梭；续轮第一梭换向卡为 '+(join.join(', ')||'无')+'。表孔列为首轮各卡从左到右的表纱。</p><table><thead><tr><th>梭</th><th>转卡</th><th>换向卡</th><th>表孔</th></tr></thead><tbody>'+turns+'</tbody></table><h2>尾纱累计转数</h2><p>单位为四分之一转；正为 F，负为 B。峰值为从开局起累计转数的最大绝对值。续织时各卡相位与捻转连续。</p><table><thead><tr><th>卡</th><th>首轮净转</th><th>首轮峰值</th><th>两轮净转</th><th>两轮峰值</th><th>首轮末近上孔</th></tr></thead><tbody>'+twist+'</tbody></table><h2>织样 · 连续两轮</h2>'+ribbon(p,twice.rows)+'</html>';
  }
  return {ribbon,sheet};
})();
if (typeof module!=='undefined') module.exports=Paper;
