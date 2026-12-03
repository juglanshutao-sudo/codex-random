(function (root, factory) {
  const api = factory();
  if (typeof module === 'object' && module.exports) module.exports = api;
  else root.Matinee = api;
})(globalThis, function () {
  'use strict';
  const moves = {U:[0,-1], R:[1,0], D:[0,1], L:[-1,0], W:[0,0]};
  const raw = [
    ['首映', '第一卷', '先去左边踩住 A，再封卷。让下一班从中央穿过 A 门。', 12,
      ['#########','#a..#####','###S.A.E#','###..####','#########']],
    ['侧幕', '第二卷', '替身要绕去下层的 A 触点，现场可以先到门口等候。', 15,
      ['##########','#S...A..E#','#.##.#####','#.##.#####','#...a#####','##########']],
    ['换场', '第三卷', '先后打开 A、B。胶片不能停在第一个触点上。', 18,
      ['###########','#a...b#####','###.#######','#..S.A.B.E#','###########']],
    ['返照', '第四卷', '片道依次经过 A、B、A。准备让替身折返一次。', 24,
      ['############','#a...b######','###.########','#..S.A.B.AE#','############']],
    ['终映', '第五卷', '现场绕过弯折的片道，替身按 B、A、B 的顺序换位。', 26,
      ['############','#a...b######','###.########','#..S.B...###','########A###','######E.B###','############']]
  ];
  const stages = raw.map(([name,ordinal,tip,limit,rows], id) => {
    const width = rows[0].length;
    if (rows.some(row => row.length !== width)) throw Error('地图宽度不一致');
    const cells = rows.join('');
    return {id,name,ordinal,tip,limit,rows,width,start:cells.indexOf('S'),exit:cells.indexOf('E'),cells};
  });
  function plates(stage, live, echo) {
    const underfoot=[stage.cells[live],stage.cells[echo]];
    return {A:underfoot.includes('a'), B:underfoot.includes('b')};
  }
  function step(stage, pos, action, echo=-1) {
    if (!Object.hasOwn(moves,action)) throw Error('动作无法识别');
    const [dx,dy] = moves[action];
    if (!dx && !dy) return pos;
    const x=pos%stage.width+dx, y=Math.floor(pos/stage.width)+dy;
    if(x<0||x>=stage.width||y<0||y>=stage.rows.length) return pos;
    const dest=y*stage.width+x, tile=stage.cells[dest];
    if(tile==='#'||((tile==='A'||tile==='B')&&!plates(stage,pos,echo)[tile])) return pos;
    return dest;
  }
  function trace(stage,actions,ghost=[]) {
    const positions=[stage.start];
    for(let t=0;t<actions.length;t++) {
      const echo=ghost.length ? ghost[Math.min(t,ghost.length-1)] : -1;
      positions.push(step(stage,positions[t],actions[t],echo));
    }
    return positions;
  }
  function inspect(input) {
    if (!input || input.version!==1 || !Number.isInteger(input.stage) || !stages[input.stage]) throw Error('不是支持的放映谱');
    const stage=stages[input.stage];
    const {record,live,phase}=input;
    if (!['record','live'].includes(phase) || [record,live].some(s=>typeof s!=='string'||s.length>stage.limit||/[^URDLW]/.test(s))) throw Error('胶片拍数或动作有误');
    if ((phase==='record' && live.length) || (phase==='live' && !record.length)) throw Error('班次记录不一致');
    const echo=trace(stage,record), route=trace(stage,live,echo);
    if (route.slice(0,-1).includes(stage.exit)) throw Error('到达银幕后仍有动作');
    const won=phase==='live' && route.at(-1)===stage.exit;
    return {stage,echo,route,won};
  }
  function cueSheet(input) {
    const {stage,route,echo}=inspect(input);
    const live=input.phase==='live';
    const actions=live?input.live:input.record;
    const positions=live?route:echo;
    function switchesAt(t) {
      const other=live?echo[Math.min(t,echo.length-1)]:-1;
      return plates(stage,positions[t],other);
    }
    return Array.from(actions,(action,index)=>{
      const t=index+1;
      const before=switchesAt(index), after=switchesAt(t);
      const from=positions[index], to=positions[t];
      const [dx,dy]=moves[action];
      const target=stage.cells[from+dx+stage.width*dy];
      const gate=target==='A'||target==='B'?target:'';
      let result='move';
      if(action==='W') result='wait';
      else if(from===to) result=gate?'closed':'wall';
      else if(gate) result='cross';
      else if(to===stage.exit) result='finish';
      const changes=['A','B'].filter(key=>before[key]!==after[key]);
      return {t,action,before,after,result,gate,changes,held:live&&t>input.record.length};
    });
  }
  function blank(id) { return {version:1,stage:id,phase:'record',record:'',live:''}; }
  return {stages,moves,plates,step,trace,inspect,blank,cueSheet};
});
