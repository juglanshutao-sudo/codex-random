const fs = require('node:fs');
const path = require('node:path');
const g = require('./geometry');
const {exercise} = require('./paper');
const out = path.join(__dirname,'plates');
fs.mkdirSync(out,{recursive:true});
function strip(edition,ring,dir) {
  const blocks=g.pulseRects(edition,ring,dir,3);
  return '<svg viewBox="0 0 72 3" preserveAspectRatio="none">'+blocks+'</svg>';
}
function guide() {
  const marks=[0,...g.radii].map((r,i)=>'<path d="M '+(4+r)+' 1v3" stroke="black" stroke-width=".25"/><text x="'+(4+r)+'" y="7.2" text-anchor="middle">'+(i||'轴')+'</text>').join('');
  return '<svg class="guide" width="65mm" height="10mm" viewBox="0 0 65 10"><rect x=".15" y=".15" width="64.7" height="9.7" fill="white" stroke="black" stroke-dasharray="1 1" stroke-width=".3"/><g font-size="2.8">'+marks+'</g></svg>';
}
function trialCard(edition) {
  const trials=exercise(edition);
  const lines=['逆','顺'].map((dir,index)=>{
    const phases=trials.slice(index*5,index*5+5).map(t=>'<span>'+t.phase+' □</span>').join('');
    return '<div class="trialrow"><b>'+dir+'时针</b>'+phases+'</div>';
  }).join('');
  return '<div class="trial"><h3>遮谱读墨 · 环 '+(trials[0].ring+1)+' / '+g.radii[trials[0].ring]+' mm</h3>'+
    '<p>先遮住上方谱，每行回零，按方向拨到格号并停下。黑涂实，白画圈，未读留空。到网页“录入纸上测读”核对。</p>'+
    lines+'<div>实量校准线 ______ mm　　光照 / 备注 __________________</div></div>';
}
const sheets = g.editions.map(e=>{
  fs.writeFileSync(path.join(out,e.id+'.svg'),g.svg(e)+'\n');
  const score=g.radii.map((r,i)=>'<div class="row"><span>环 '+(i+1)+' · '+r+' mm</span>'+strip(e,i,-1)+strip(e,i,1)+'</div>').join('');
  return '<section><article><div class="small">INKPHASE DISCS　/　黑白转色谱</div><h1>'+e.name+' <em>'+e.english+'</em></h1><div class="disc">'+g.svg(e)+'</div><div class="legend">图版 '+e.no+'　／　外径 120 mm　／　中心孔 2 mm</div><div class="cal"></div><div class="label">50 mm 校准线 · 用直尺量两端之间的距离</div></article>'+
    '<aside><div class="small">折页 '+e.no+' / 03　　纸上读谱</div><h2>墨与停顿</h2><p>'+e.text+'</p><ol>'+
    '<li>选 A4 横向、实际大小或 100%，测左页标尺。沿圆盘外缘裁下，在中心圈开孔，以松装的分脚钉把盘固定在废卡纸上。</li>'+
    '<li>剪下方框内的读尺，将“轴”线对准盘心，数字沿半径向外。把读尺的直边固定在十二点位置，观察所选数字线旁的纸盘。</li>'+
    '<li>令盘边黑三角对准固定读尺，记为第 0 格。每回只拨一小刻，再停下读黑或白。整圈 72 格，六小格为一长刻。</li>'+
    '</ol>'+guide()+'<div class="label">裁下读尺 · 数字为环号，由内向外</div><h3>同一观察线，一圈的两种走法</h3>'+
    '<div class="row heading"><span>采样半径</span><b>↺ 逆时针</b><b>↻ 顺时针</b></div>'+score+
    '<div class="label">每条从左至右读 0—71 格，黑段为墨。回到三角可从头核对。</div>'+
    '<div class="note">观察手记　环 ____　转向 ____　格 ____　所见 __________</div>'+trialCard(e)+'<footer>中缝可折 · 裁切前先保留整套折页的副本</footer></aside></section>';
});
const styles=`@page{size:A4 landscape;margin:0}*{box-sizing:border-box}html,body{margin:0;color:#000;background:#fff;font:3.1mm/1.65 "Noto Sans CJK SC",sans-serif}section{display:grid;grid-template-columns:148.5mm 148.5mm;width:297mm;height:210mm;break-after:page}section:last-child{break-after:auto}article,aside{position:relative;padding:10mm 12mm}article{border-right:.2mm dashed #777}h1,h2,h3,p{margin:0}h1,h2,h3{font-family:"Noto Serif CJK SC",serif}h1{font-size:12mm;line-height:1.45;margin:1mm 0 3mm}h1 em{font:italic 7mm Georgia,serif;margin-left:2mm}h2{font-size:7.5mm;margin:2mm 0}h3{margin:4mm 0 2mm;font-size:4mm}.small,.label,footer{font-size:2.7mm}.small{border-bottom:.28mm solid;padding-bottom:2mm;letter-spacing:.3mm}.disc{width:120mm;height:120mm;margin:0 auto}.disc svg{display:block;width:120mm;height:120mm}.legend{margin:4mm 0;font-weight:bold}.cal{width:50mm;height:2mm;border:.22mm solid;border-top:0}.label{margin-top:1mm}ol{padding-left:5mm;margin:3mm 0}li{margin-bottom:2mm}.guide{display:block}.row{display:grid;grid-template-columns:25mm 1fr 1fr;gap:3mm;align-items:center;font-size:2.8mm;min-height:5.4mm}.row svg{width:100%;height:2.8mm;border:.2mm solid #555}.note{border-top:.2mm solid;padding-top:3mm;margin-top:4mm}.trial{border-top:.2mm solid;margin-top:2mm;padding-top:.8mm;font-size:2.7mm}.trial h3{margin:0 0 .5mm;font-size:3.8mm}.trial p{margin:0 0 .5mm}.trialrow{display:grid;grid-template-columns:20mm repeat(5,1fr);border-bottom:.15mm solid #aaa;line-height:1.7}footer{position:absolute;bottom:8mm;left:12mm}`;
fs.writeFileSync(path.join(out,'folio.html'),'<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>黑白转色谱 · A4 折页</title><style>'+styles+'</style>'+sheets.join('')+'</html>');
console.log('Built three 120 mm SVG discs and three A4 landscape folding sheets.');
