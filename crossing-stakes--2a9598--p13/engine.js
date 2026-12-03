/** Crossing Stakes. All transitions are pure and every command is replayable. */
(function (root, build) {
  const api = build();
  if (typeof module === 'object' && module.exports) module.exports = api;
  else root.Crossing = api;
})(globalThis, () => {
  const ROUTES = ['脊线', '溪线'];
  const MAX = 9, DAYS = 5;
  const GATES = [3, 6];
  const PAIRS = [[[0,1],[2,3]], [[0,2],[1,3]], [[0,3],[1,2]]];
  // Training tape begins with two advances and a deliberate weather front.
  const COURSE = [[1,3,5,4],[1,3,5,4],[1,3,5,4],[1,1,1,1],
    [1,3,5,4],[1,3,5,4],[1,3,5,4],[1,3,5,4],[6,6,6,6],
    [1,3,5,4],[1,3,5,4],[1,3,5,4],[1,3,5,4],[1,3,5,4]];
  function roll(seed, index) {
    if(seed === '024' && index < COURSE.length) return [...COURSE[index]];
    let h = 2166136261;
    for(const c of seed + '/' + index) h = Math.imul(h ^ c.charCodeAt(0), 16777619);
    return Array.from({length:4}, () => {
      h += 0x6D2B79F5;
      let t = Math.imul(h ^ h >>> 15, 1 | h);
      t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t;
      return 1 + Math.floor(((t ^ t >>> 14) >>> 0) / 4294967296 * 6);
    });
  }
  function routes(dice, pos) {
    return PAIRS.map(pair => pair.map((ids, side) => {
      const sum = dice[ids[0]] + dice[ids[1]];
      const rem = pair[1-side].reduce((a,i) => a+dice[i],0);
      const r = sum>=4 && sum<=6 ? 0 : sum>=8 && sum<=10 ? 1 : -1;
      return {ids, sum, rem, r, steps:rem>=7 ? 2:1, legal:r>=0 && pos[r]<MAX};
    }));
  }
  function start(seed='024') {
    return {seed, day:1, i:0, dice:roll(seed,0), pos:[0,0], anchor:[0,0], last:-1, phase:'pick',
      gate:0, message:'第一掷已就位，选择一组骰子出发。', trace:[], result:null, settled:false};
  }
  function slide(pos, anchor, last) {
    const end = [...pos], trace=[], spent=new Set();
    function drop(r, n) {
      const old=end[r];
      end[r]=Math.max(anchor[r], old-n);
      trace.push({r,from:old,to:end[r]});
      for(const k of [...GATES].reverse()) if(old>=k && end[r]<k && !spent.has(k)) {
        spent.add(k);
        drop(1-r,2);
      }
    }
    if(last>=0) drop(last,3);
    return {end,trace};
  }
  function settle(s) {
    s.anchor=[...s.pos]; s.settled=true;
    if(s.pos.every(n => n===MAX) || s.day===DAYS) {
      s.phase='end'; s.result=s.pos.every(n=>n===MAX)?'win':'loss';
    } else s.phase='camp';
  }
  function expose(s) {
    s.dice=roll(s.seed,++s.i);
    if(routes(s.dice,s.pos).flat().some(x=>x.legal)) {
      s.phase='pick'; s.message='查看配对，决定由哪条路线推进。';
    } else {
      const fall=slide(s.pos,s.anchor,s.last);
      s.pos=fall.end; s.trace=fall.trace;
      s.message=s.last<0 ? '失手。新日尚未出发，两队原地扎营。' : '失手。'+s.trace.map(x=>ROUTES[x.r]+' '+x.from+' → '+x.to).join('，')+'。';
      settle(s);
    }
  }
  function newGame(seed='024') {
    const s=start(String(seed));
    if(!routes(s.dice,s.pos).flat().some(x=>x.legal)) {
      s.message='首掷失手，两队原地扎营。'; settle(s);
    }
    return s;
  }
  function act(prev, cmd) {
    const s=JSON.parse(JSON.stringify(prev));
    const [op,v]=cmd.split(':');
    if(s.phase==='pick' && op==='pick' && /^[0-5]$/.test(v)) {
      const opt=routes(s.dice,s.pos).flat()[Number(v)];
      if(!opt.legal) throw Error('该配对不可前进');
      const {r,steps}=opt, old=s.pos[r];
      s.pos[r]=Math.min(MAX,old+steps); s.last=r;
      s.gate=GATES.find(k=>old<k && s.pos[r]>=k)||0;
      s.phase=s.gate?'gate':'press';
      s.message=ROUTES[r]+'从 '+old+' 前进到 '+s.pos[r]+'。'+(s.gate?'抵达交点，选一队设锚。':'现在可以扎营或继续掷骰。');
    } else if(s.phase==='gate' && op==='anchor' && /^[01]$/.test(v)) {
      const r=Number(v); s.anchor[r]=s.pos[r]; s.phase='press';
      s.message=ROUTES[r]+'在 '+s.pos[r]+' 格设锚，本日滑落到此为止。';
    } else if(s.phase==='press' && cmd==='bank') {
      s.message='扎营。两队进度均已保住。'; settle(s);
    } else if(s.phase==='press' && cmd==='roll') expose(s);
    else if(s.phase==='camp' && cmd==='next') {
      s.day++; s.last=-1; s.trace=[]; s.settled=false; s.gate=0; expose(s);
    } else throw Error('这一步不能执行');
    return s;
  }
  function replay(seed, commands) { return commands.reduce(act,newGame(seed)); }
  return {ROUTES,MAX,DAYS,GATES,PAIRS,roll,routes,newGame,act,slide,replay};
});
