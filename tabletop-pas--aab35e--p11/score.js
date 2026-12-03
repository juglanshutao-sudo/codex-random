/* Shared by the stage, paper parts, and offline verifier. Units: cm, degrees, quarter-note beats. */
'use strict';
const PasScore = (() => {
  const stations = { '西': [9,8], '中': [12,8], '东': [15,8], '远': [12,5], '近': [12,10.5] };
  const home = { L: [6,12.5], R: [18,12.5] };
  const labels = { L: '甲', R: '乙' };
  const tempos = { stage: 48, study: 36 };
  const grip = 4.5;
  const pencil = 15;
  const sections = [
    {name:'试水', direction:'甲把笔送出三厘米。乙先看着，等笔走完才靠近。', rows:[
      [2,'wait'],[4,'push','中'],[2,'wait'],[2,'take','R'],[1,'wait'],[1,'leave','L'],[3,'turn','R',-18],[1,'wait']]},
    {name:'迟半拍', direction:'乙往东走。甲迟半拍才伸手，共握也只留半拍。', rows:[
      [3,'push','东'],[0.5,'wait'],[1.5,'take','L'],[0.5,'wait'],[1.5,'leave','R'],[3,'turn','L',18],[3,'push','中'],[3,'wait']]},
    {name:'顶住', direction:'两指隔着九厘米，往近、往中、又往近。让观众看见一次没有分出输赢的拉锯。', rows:[
      [1,'take','R'],[1,'wait'],[2,'push','近'],[2,'push','中'],[2,'push','近'],[1,'wait'],[1,'leave','L'],[3,'turn','R',24],[3,'wait']]},
    {name:'避雨', direction:'乙把笔送远，甲来托住。两人第一次一起绕甲指转，像替对方遮住一滴雨。', rows:[
      [3,'push','远'],[2,'take','L'],[2,'wait'],[4,'turn','L',-24],[1,'wait'],[2,'leave','R'],[2,'wait']]},
    {name:'归还', direction:'先回西站，再重走开头那三厘米。甲这次给乙两拍来握稳。', rows:[
      [4,'push','西'],[1,'wait'],[3,'push','中'],[2,'take','R'],[2,'wait'],[1,'leave','L'],[2,'turn','R',-18],[1,'wait']]},
    {name:'留白', direction:'乙把斜笔抹平，送回西站。甲留下。最后四拍让静止也占满时间。', rows:[
      [3,'turn','R',18],[3,'push','西'],[2,'take','L'],[2,'wait'],[2,'leave','R'],[4,'wait']]}
  ];
  const other = h => h === 'L' ? 'R' : 'L';
  const radians = degrees => degrees * Math.PI / 180;
  function point(s, offset) {
    return [s.x + offset*Math.cos(radians(s.a)), s.y + offset*Math.sin(radians(s.a))];
  }
  function tip(s, hand) { return point(s, hand === 'L' ? -grip : grip); }
  function settle(start, op, arg, amount, fraction) {
    const s = {...start};
    const u = fraction * fraction * (3-2*fraction);
    if (op === 'push') {
      const target = stations[arg];
      s.x += (target[0]-s.x)*u;
      s.y += (target[1]-s.y)*u;
    } else if (op === 'turn') {
      const pivot = tip(start,arg);
      s.a += amount*u;
      const moving = tip(s,arg);
      s.x += pivot[0]-moving[0];
      s.y += pivot[1]-moving[1];
    } else if (op === 'take' && fraction >= 1) {
      s[arg] = true;
    } else if (op === 'leave' && fraction > 0) {
      s[arg] = false;
    }
    return s;
  }
  let state = {x:9,y:8,a:0,L:true,R:false};
  const events = [];
  let total = 0;
  sections.forEach((sec,section) => {
    sec.start = total;
    sec.rows.forEach(([beats,op,arg,amount],ordinal) => {
      const next = settle(state,op,arg,amount,1);
      events.push({id:events.length,section,ordinal,beats,begin:total,end:total+beats,op,arg,amount,from:state,to:next});
      total += beats;
      state = next;
    });
    sec.end = total;
  });
  function at(beat) {
    const t = Math.max(0,Math.min(total,Number.isFinite(beat) ? beat : 0));
    const e = events.find(e=>t<e.end) || events[events.length-1];
    const fraction = (t-e.begin)/e.beats;
    const s = settle(e.from,e.op,e.arg,e.amount,fraction);
    const hands = {};
    for (const h of ['L','R']) {
      const touch = tip(s,h);
      let approach = Number(s[h]);
      if (e.arg === h && (e.op === 'take' || e.op === 'leave')) {
        const u = fraction*fraction*(3-2*fraction);
        approach = e.op === 'take' ? u : 1-u;
      }
      hands[h] = home[h].map((v,i)=>v+(touch[i]-v)*approach);
    }
    return {e, s, hands, fraction};
  }
  const place = h => h === 'L' ? '左握点' : '右握点';
  function cue(e,h) {
    const active = e.from[h], side = place(h);
    switch(e.op) {
      case 'take': return h === e.arg ? '从歇点伸向'+side+'，拍尾才按住' : '按住'+side+'，等对手指腹落定';
      case 'leave': return h === e.arg ? '松指，退回自己的歇点' : '留指按稳，接过重量';
      case 'push': return active ? (e.from[other(h)]?'随对方一起平推':'平推')+'，笔心到「'+e.arg+'」' : '停在歇点，看笔心走到「'+e.arg+'」';
      case 'turn': {
        if (!active) return '停在歇点，看笔身转动';
        const rotation = (e.amount>0?'顺时针':'逆时针')+Math.abs(e.amount)+'°';
        if (e.arg !== h) return '指随笔侧，绕'+labels[e.arg]+'指'+rotation;
        return '定住'+side+'，'+(e.from[other(h)]?'让对手带笔':'拇指轻拨笔身')+rotation;
      }
      default: return active ? '指腹留在'+side+'，静候' : '手停歇点，静候';
    }
  }
  const move = e => ({wait:'等',push:'推至'+(e.arg||''),take:(labels[e.arg]||'')+'接',leave:(labels[e.arg]||'')+'让',turn:'绕'+(labels[e.arg]||'')+'转'}[e.op]);
  const contact = s => s.L && s.R ? '甲乙共握' : s.L ? '甲留指' : '乙留指';
  function count(e) {
    const n = e.begin-sections[e.section].start;
    return String(Math.floor(n)+1)+(n%1?' 后半':'');
  }
  const seconds = (beats,version) => beats*60/tempos[version];
  const beatAt = (time,version) => time*tempos[version]/60;
  function marks() {
    let svg='';
    for(let x=1;x<24;x++) svg+='<path class="grid" d="M'+(x*10)+' 5v140"/>';
    for(let y=1;y<15;y++) svg+='<path class="grid" d="M5 '+(y*10)+'h230"/>';
    Object.entries(stations).forEach(([name,[x,y]]) => {
      svg+='<g transform="translate('+x*10+' '+y*10+')"><path class="cross" d="M-3 0h6m-3 -3v6"/><text class="mark" x="4" y="-2">'+name+'</text></g>';
    });
    Object.entries(home).forEach(([h,[x,y]]) => {
      svg+='<g transform="translate('+x*10+' '+y*10+')"><circle class="rest" r="3.2"/><text class="mark" x="'+(h==='L'?-5:5)+'" y="1.6" text-anchor="'+(h==='L'?'end':'start')+'">'+labels[h]+'歇点</text></g>';
    });
    return svg;
  }
  const matStyle = '.grid{stroke:#beaF91;stroke-width:.15}.cross{fill:none;stroke:#524a37;stroke-width:.55}.rest{fill:none;stroke:#645b44;stroke-width:.5;stroke-dasharray:1 1}.mark{font:4px system-ui,sans-serif;fill:#4d493b}';
  function matSVG() {
    return '<svg xmlns="http://www.w3.org/2000/svg" width="240mm" height="150mm" viewBox="0 0 240 150" role="img" aria-label="二十四乘十五厘米站位桌垫"><style>'+matStyle+'</style><rect x=".3" y=".3" width="239.4" height="149.4" fill="#fffdf6" stroke="#554f40" stroke-width=".5"/>'+marks()+'<g fill="#37382d" font-family="system-ui,sans-serif"><text x="7" y="10" font-size="4">交班　／　桌垫</text><text x="233" y="10" font-size="3.3" text-anchor="end">远端 ↑</text><text x="120" y="145" font-size="3.3" text-anchor="middle">两人并排坐在这一边　↓</text><path d="M8 138v3m0-1.5h50m0-1.5v3" fill="none" stroke="#37382d" stroke-width=".5"/><text x="34" y="137" text-anchor="middle" font-size="3">校准 5 cm</text></g></svg>';
  }
  function reading(beat) {
    const {e}=at(beat), offset=Math.max(0,Math.min(16,beat-sections[e.section].start));
    return {number:Math.min(16,Math.floor(offset)+1), half:offset>=16?'收束':offset%1<.5?'前半':'后半'};
  }
  const lessons = [
    {id:'short',section:1,title:'迟半拍',setup:'乙按右握点，笔心在东站，笔尖向右上偏 18°。甲先在歇点等。',lead:.5},
    {id:'long',section:4,title:'归还',setup:'甲按左握点，笔心在中站，笔身水平。乙从自己的歇点伸手。',lead:0}
  ].map(def=>{
    const take=events.find(e=>e.section===def.section && e.op==='take');
    const leave=events.find(e=>e.section===def.section && e.op==='leave');
    return {...def,begin:take.begin-def.lead,take:take.begin,touch:take.end,release:leave.begin,end:leave.end,giver:leave.arg,receiver:take.arg};
  });
  function landmark(e,s) {
    let anchor;
    if(e.op==='push') anchor='笔心向「'+e.arg+'」站';
    else if(e.op==='turn') anchor='绕'+labels[e.arg]+(e.arg==='L'?'的左':'的右')+'握点';
    else {
      let name='',nearest=Infinity;
      for(const [candidate,[x,y]] of Object.entries(stations)){
        const d=Math.hypot(s.x-x,s.y-y);
        if(d<nearest){nearest=d;name=candidate;}
      }
      anchor=nearest<.05?'笔心在「'+name+'」站':'笔心距「'+name+'」站 '+nearest.toFixed(1)+' cm';
    }
    const hands=['L','R'].map(h=>{
      if(e.arg===h && e.op==='leave')return labels[h]+'退向歇点';
      if(e.arg===h && e.op==='take')return labels[h]+'伸向'+(h==='L'?'左':'右')+'握点';
      return labels[h]+(s[h]?(h==='L'?'按左点':'按右点'):'停歇点');
    });
    return anchor+'　·　'+hands.join('，');
  }
  return {reading,lessons,landmark,sections,events,total,stations,home,labels,grip,pencil,tempos,at,tip,point,cue,count,move,contact,seconds,beatAt,marks,matStyle,matSVG};
})();
if(typeof module !== 'undefined' && module.exports) module.exports = PasScore;
