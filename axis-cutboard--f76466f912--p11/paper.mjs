import {cut,esc,projectionText,sideText,validate,gaze} from './model.mjs';
import {frame,stage} from './drawing.mjs';
export function asPaper(doc){
  const sheets=doc.shots.map((s,i)=>{
    const w=cut(doc.shots[i-1],s);
    const pair=w.old?sideText(w.old)+' → '+sideText(w.v):sideText(w.v);
    const eyes=['a','b'].map(k=>k.toUpperCase()+' '+gaze(s,w.v,k).label).join(' · ');
    return `<article><h2>${String(i+1).padStart(2,'0')}　${esc(s.title)}</h2><div class="pair">${frame(s)}<svg viewBox="0 0 552 350" aria-label="本镜舞台">${stage(s,'')}</svg></div><p>${s.seconds} 秒 · ${s.lens} mm · ${esc(projectionText(w.v))} · ${esc(pair)}</p><p>视线　${eyes}</p><p><b>${w.title}</b>　${w.detail}</p><p class="note">${esc(s.note)}</p></article>`;
  }).join('');
  const payload=JSON.stringify(doc).replace(/</g,'\\u003c');
  return `<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>${esc(doc.title)} · 分镜纸</title><style>*{box-sizing:border-box}body{max-width:960px;margin:32px auto;padding:0 20px;font:15px/1.5 system-ui,sans-serif;color:#283830;background:#faf8ef}h1{font:700 34px serif}h2{font-size:20px}article{break-inside:avoid;border-top:2px solid #3c5548;padding:8px 0}.pair{display:grid;align-items:center;grid-template-columns:1.6fr 1fr;gap:8px}.pair svg{width:100%;display:block}p{margin:6px 0}.note{white-space:pre-wrap}h1,h2,p{overflow-wrap:anywhere}@page{size:A4;margin:13mm}@media print{body{background:white;margin:0;padding:0;font-size:10pt}h1{font-size:22pt}.help{display:none}*{print-color-adjust:exact}}</style><h1>${esc(doc.title)}</h1><p>双人戏分镜纸　/　${doc.shots.length} 镜 · ${doc.shots.reduce((n,s)=>n+s.seconds,0)} 秒</p><p>舞台虚线为 A→B 动作轴。沿箭头看，右手为＋侧。</p><p class="help">浏览器打印可保存为 PDF。在「转场的那一侧」打开此 HTML，可继续编辑全部镜头。</p>${sheets}<script type="application/json" id="axis-project">${payload}</script></html>`;
}
export function readProject(raw){
  if(raw.trimStart().startsWith('<')){
    const found=raw.match(/<script type="application\/json" id="axis-project">([\s\S]*?)<\/script>/);
    if(!found)throw Error('这份 HTML 未包含分镜工程。');
    raw=found[1];
  }
  return validate(JSON.parse(raw));
}
