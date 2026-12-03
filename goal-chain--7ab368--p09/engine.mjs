export const W = 9, H = 7, LIMIT = 36;
export const pos = (s) => (s.charCodeAt(0) - 65) + (Number(s[1]) - 1) * W;
export const name = (p) => String.fromCharCode(65 + p % W) + (1 + Math.floor(p / W));
const directions = [[-1,-1],[0,-1],[1,-1],[-1,0],[1,0],[-1,1],[0,1],[1,1]];
const inside = (x,y) => x >= 0 && x < W && y >= 0 && y < H;
const valid = p => Number.isInteger(p) && p >= 0 && p < W * H;
export const goal = (p) => p % W === W - 1 ? 'east' : p % W === 0 ? 'west' : null;

export function leaps(ball, bridges) {
  const options = [];
  const occupied = new Set(bridges);
  for (const [dx,dy] of directions) {
    let x = ball % W + dx;
    let y = Math.floor(ball / W) + dy;
    const over = [];
    while (inside(x,y) && occupied.has(y * W + x)) {
      over.push(y * W + x);
      x += dx;
      y += dy;
    }
    if (over.length && inside(x,y)) options.push({to:y*W+x, over});
  }
  return options;
}

export function solve(ball, bridges, team) {
  // Breadth first. Each jump removes at least one bridge. Only small chapters call this.
  const queue = [{ball, bridges, path:[]}], seen = new Set();
  for (let n = 0; n < queue.length; n++) {
    const point = queue[n];
    const key = point.ball + '/' + point.bridges.join(',');
    if (seen.has(key)) continue;
    seen.add(key);
    for (const hop of leaps(point.ball, point.bridges)) {
      const path = [...point.path, hop];
      if (goal(hop.to) === team) return path;
      if (!goal(hop.to)) queue.push({ball:hop.to, bridges:point.bridges.filter(p => !hop.over.includes(p)), path});
    }
  }
  return null;
}

export const scenarios = [
  {id:'switchback',title:'折线破门',tag:'转向',note:'从中场找到转身空间，再沿边路把球送进东门。',ball:'D4',pieces:'C5 D3 E3 F3 F4 G5 H5 B2 H2',team:'east'},
  {id:'retreat',title:'回撤借道',tag:'回撤',note:'正前方的空地断了桥。先找一段能把球送回进攻轴线的退路。',ball:'E4',pieces:'F1 D6 G3 F2 D5 E7 B6 D2 B1 D3 H3 B3',team:'east'},
  {id:'reverse',title:'逆向渗透',tag:'换边',note:'这次攻西门。沿途有几座走起来顺手、却不能接应下一跳的桥。',ball:'F3',pieces:'H6 C3 D1 F4 C4 G5 G1 F5 F1 H3 G2 B1',team:'west'},
  {id:'night',title:'终场绕行',tag:'长链',note:'最后一张战术纸。跨过的桥会被收走，先看好后半程的接力点。',ball:'D4',pieces:'D7 C4 D2 F4 C2 E3 D5 B1 G6 C3 D1 H3',team:'east'},
  {id:'duel',title:'本地双人赛',tag:'联赛',note:'两人共用棋子。橙方攻东，蓝方攻西，每手可放一枚桥子，或连续持球。',ball:'E4',pieces:'',team:'east'}
];
export function start(id) {
  const config = scenarios.find(x => x.id === id);
  if (!config) throw Error('未知开局。');
  return {id, ball:pos(config.ball), bridges:config.pieces ? config.pieces.split(' ').map(pos) : [],
    team:config.team, turn:1, chain:[], result:null};
}
export function apply(s, action) {
  if (!action || typeof action !== 'object' || Array.isArray(action) || s.result) throw Error('当前无法行动。');
  const solo = s.id !== 'duel';
  const end = (next) => {
    if (solo) return {...next,result:'miss'};
    if (s.turn >= LIMIT) return {...next,result:'draw'};
    return {...next,turn:s.turn+1,team:s.team==='east'?'west':'east',chain:[]};
  };
  if (action.type === 'stop') {
    if (Object.keys(action).length !== 1 || !s.chain.length) throw Error('先完成一段跳球，才能停球。');
    return end(s);
  }
  if (!valid(action.to) || Object.keys(action).length !== 2) throw Error('落点超出球场或记录格式不符。');
  if (action.type === 'place') {
    if (solo || s.chain.length || s.ball === action.to || s.bridges.includes(action.to) || goal(action.to))
      throw Error('只能在双方局的空白内场放桥，每手限一枚。');
    return end({...s,bridges:[...s.bridges,action.to]});
  }
  if (action.type !== 'jump') throw Error('未知操作。');
  const hop = leaps(s.ball, s.bridges).find(j => j.to === action.to);
  if (!hop) throw Error('须越过连续桥子，落在紧接的第一个空格。');
  const next = {...s,ball:hop.to,bridges:s.bridges.filter(p=>!hop.over.includes(p)),
    chain:[...s.chain,{from:s.ball,...hop}]};
  if (goal(next.ball)) return {...next,result:goal(next.ball)};
  if (solo && !leaps(next.ball,next.bridges).length) return {...next,result:'miss'};
  return next;
}
export const record = (id,actions=[]) => ({format:'endline/1',id,actions});
export function validate(data) {
  if (!data || data.format !== 'endline/1' || !Array.isArray(data.actions) || data.actions.length > 160)
    throw Error('局谱格式或长度无效。');
  const states = [start(data.id)];
  for (const [i,a] of data.actions.entries()) {
    try { states.push(apply(states.at(-1),a)); }
    catch (e) { throw Error('第 '+(i+1)+' 项无效。'+e.message); }
  }
  return states;
}

// Analyze each legal first jump in the small single-possession chapters.
export function continuations(state) {
  if(state.id==='duel'||state.result)return [];
  return leaps(state.ball,state.bridges).map(hop=>{
    const first={type:'jump',to:hop.to};
    const next=apply(state,first);
    let suffix=[];
    if(!next.result)suffix=solve(next.ball,next.bridges,next.team);
    const wins=next.result===next.team||(!next.result&&suffix!==null);
    return {to:hop.to,over:hop.over,wins,
      actions:[first,...(suffix||[]).map(h=>({type:'jump',to:h.to}))]};
  });
}
