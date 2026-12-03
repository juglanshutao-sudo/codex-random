'use strict';
const Draft = (() => {
  const palette = [
    {name:'靛青',hex:'#263b50'}, {name:'茜红',hex:'#aa4438'},
    {name:'麦金',hex:'#d6a04b'}, {name:'原麻',hex:'#f0dfb9'},
    {name:'松石',hex:'#4f827c'}
  ];
  const convention = '织者在近端，卡片从左向右编号。标字面向右，在右侧看 A–D 顺时针排列。起孔位于近上角。F 让卡顶远离织者，B 让卡顶靠近织者，每次 90° 后过纬一次。俯视从近至远，S 线从右穿左，Z 线从左穿右。织样首梭在底部。';
  function sample() {
    const cards = Array.from({length:16},(_,i) => {
      const n = Math.min(i,15-i);
      const holes = n === 0 ? [1,1,1,1] : n === 1 ? [2,2,2,2] :
        n === 2 ? [0,0,0,0] : n === 7 ? [2,1,2,0] : [0,3,1,0];
      return {holes,thread:i<8?'S':'Z',start:(7-n)%4};
    });
    const picks = Array.from({length:16},(_,i) => (i<8?'F':'B').repeat(cards.length));
    return {format:'four-hole-score/1',name:'山涧回纹',palette:structuredClone(palette),cards,picks};
  }
  function validate(p) {
    const fail = reason => { throw Error(reason); };
    if (!p || p.format !== 'four-hole-score/1') fail('不支持的工程格式');
    if (typeof p.name !== 'string' || !p.name.trim() || p.name.length > 60 || /[\u0000-\u001f]/.test(p.name)) fail('名称须为 1–60 个可见字符');
    if (!Array.isArray(p.palette) || !p.palette.length || p.palette.length > 12 ||
        !p.palette.every(y=>y && typeof y.name==='string' && y.name.trim() && y.name.length<=20 && !/[\u0000-\u001f]/.test(y.name) && /^#[0-9a-f]{6}$/i.test(y.hex))) fail('色卡名称或 RGB 色值无效');
    if (!Array.isArray(p.cards) || !p.cards.length || p.cards.length > 40) fail('卡片数须为 1–40');
    for (const [i,c] of p.cards.entries()) {
      if (!c || !['S','Z'].includes(c.thread) || !Number.isInteger(c.start) || c.start<0 || c.start>3 ||
          !Array.isArray(c.holes) || c.holes.length!==4 ||
          !c.holes.every(v=>Number.isInteger(v)&&v>=0&&v<p.palette.length)) fail('卡 '+(i+1)+' 的穿法、起孔或色号无效');
    }
    if (!Array.isArray(p.picks) || !p.picks.length || p.picks.length > 128) fail('转序须为 1–128 梭');
    for (const [i,row] of p.picks.entries()) {
      if (typeof row !== 'string' || row.length!==p.cards.length || /[^FB]/.test(row)) fail('第 '+(i+1)+' 梭须为每卡指定 F 或 B');
    }
    return p;
  }
  function groups(row) {
    let start=0;
    const parts=[];
    for (let i=1;i<=row.length;i++) if (row[i]!==row[start]) {
      parts.push({first:start+1,last:i,turn:row[start]});
      start=i;
    }
    return parts;
  }
  const groupText = row => groups(row).map(g=>'卡 '+g.first+(g.first===g.last?'':'–'+g.last)+' '+g.turn).join('　');
  const esc = text => String(text).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  function bookmark(value) {
    if(!value||value.format!=='four-hole-progress/1')throw Error('无法识别织造进度');
    const project=validate(value.project);
    if(!Number.isSafeInteger(value.done)||value.done<0||value.done>999*project.picks.length)throw Error('已织梭数超出 999 轮范围');
    return {format:'four-hole-progress/1',project,done:value.done};
  }
  return {sample,validate,bookmark,groups,groupText,convention,esc};
})();
if (typeof module!=='undefined') module.exports=Draft;
