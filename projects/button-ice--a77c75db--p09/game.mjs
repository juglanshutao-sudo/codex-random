export const ICE = Object.freeze({launch: .55, tee: 7.95, house: 1.60, stone: .185, side: 2.35, hog: 4.6, back: 9.55, length: 10.25});
export const DT = 1 / 120;
export const RULESET = 'button-ice-1';
const DRAG = 1, BOUNCE = .88, EPS = 1e-8;
export const other = side => side === 'red' ? 'blue' : 'red';
const bound = (n, lo, hi) => Math.max(lo, Math.min(hi, n));
export const polarDistance = s => Math.hypot(s.x - ICE.tee, s.y);
export const inHouse = s => polarDistance(s) <= ICE.house + ICE.stone + EPS;
export const fresh = () => ({end:1, hammer:'blue', turn:0, stones:[], ends:[], log:[]});
export const sideToPlay = game => game.turn % 2 === 0 ? other(game.hammer) : game.hammer;
export const matchOver = game => game.ends.length === 2;

export function score(stones) {
  const counters = stones.filter(inHouse).sort((a,b) => polarDistance(a) - polarDistance(b));
  if (!counters.length) return {team:null, points:0, ids:[]};
  const first = counters[0].team;
  const opponent = counters.find(s => s.team !== first);
  const limit = opponent ? polarDistance(opponent) - EPS : Infinity;
  const ids = counters.filter(s => s.team === first && polarDistance(s) < limit).map(s => s.id);
  return {team:ids.length ? first : null, points:ids.length, ids};
}

export function validShot(s) {
  return s && Number.isFinite(s.angle) && s.angle >= -18 && s.angle <= 18 &&
    Number.isInteger(s.angle * 2) && Number.isInteger(s.power) && s.power >= 0 && s.power <= 100 &&
    [-1,0,1].includes(s.spin);
}

export function bodyStep(s) {
  const speed = Math.hypot(s.vx, s.vy);
  if (!speed) return;
  const next = Math.max(0, speed - DRAG * DT);
  const turn = s.spin * .105 * DT / (1 + speed * .40);
  const cos = Math.cos(turn), sin = Math.sin(turn);
  const vx = (s.vx * cos - s.vy * sin) * next / speed;
  s.vy = (s.vx * sin + s.vy * cos) * next / speed;
  s.vx = vx;
  s.x += vx * DT;
  s.y += s.vy * DT;
}

function strike(a, b) {
  const dx = b.x - a.x, dy = b.y - a.y;
  const distance = Math.hypot(dx, dy);
  const penetration = ICE.stone * 2 - distance;
  if (penetration <= 1e-9) return false;
  const nx = distance ? dx / distance : 1, ny = distance ? dy / distance : 0;
  a.x -= nx * penetration * .5; a.y -= ny * penetration * .5;
  b.x += nx * penetration * .5; b.y += ny * penetration * .5;
  const closing = (a.vx - b.vx) * nx + (a.vy - b.vy) * ny;
  if (closing <= 0) return false;
  const impulse = closing * (1 + BOUNCE) / 2;
  a.vx -= nx * impulse; a.vy -= ny * impulse;
  b.vx += nx * impulse; b.vy += ny * impulse;
  return closing > .004;
}

const view = bodies => bodies.map(({id,team,x,y}) => ({id,team,x,y}));
export function simulate(stones, team, shot, id, animate=false) {
  if (!validShot(shot)) throw Error('投壶参数超出规则范围');
  const angle = shot.angle * Math.PI / 180, speed = 2.8 + shot.power * .025;
  let bodies = stones.map(s => ({...s, vx:0, vy:0, spin:0}));
  bodies.push({id,team,x:ICE.launch,y:0,vx:speed*Math.cos(angle),vy:speed*Math.sin(angle),spin:shot.spin});
  const frames = animate ? [view(bodies)] : [], hits = new Set(), removals = [];
  for (let tick=1; tick<=1000; tick++) {
    for (const s of bodies) bodyStep(s);
    for (let pass=0; pass<4; pass++) {
      let touching = false;
      for (let i=0; i<bodies.length; i++) for (let j=i+1; j<bodies.length; j++) {
        if (strike(bodies[i], bodies[j])) {
          hits.add([bodies[i].id,bodies[j].id].sort().join('/')); touching = true;
        }
      }
      if (!touching) break;
    }
    bodies = bodies.filter(s => {
      const why = Math.abs(s.y) + ICE.stone >= ICE.side ? '边线' :
        s.x - ICE.stone > ICE.back ? '后线' : null;
      if (why) removals.push({id:s.id, why});
      return !why;
    });
    if (animate && tick % 6 === 0) frames.push(view(bodies));
    if (bodies.every(s => !s.vx && !s.vy)) {
      bodies = bodies.filter(s => {
        if (s.x - ICE.stone > ICE.hog) return true;
        removals.push({id:s.id, why:'投短'}); return false;
      });
      const final = view(bodies);
      if (animate) frames.push(final);
      return {stones:final, frames, hits:[...hits], removals, ticks:tick};
    }
  }
  throw Error('冰壶未在规定步数内停稳');
}

export function submit(game, shot, animate=false) {
  if (game.turn >= 6 || matchOver(game)) throw Error('本局已结算');
  const team = sideToPlay(game);
  const result = simulate(game.stones, team, shot, game.end+'-'+(game.turn+1), animate);
  const next = {...game, stones:result.stones, turn:game.turn+1,
    log:[...game.log, {angle:shot.angle,power:shot.power,spin:shot.spin}]};
  if (next.turn === 6) next.ends = [...game.ends,{...score(next.stones), hammer:game.hammer, end:game.end}];
  return {next,result};
}

export function nextEnd(game) {
  if (game.turn !== 6 || matchOver(game)) throw Error('当前不能换局');
  const tally = game.ends.at(-1);
  return {...game, end:game.end+1, hammer:tally.team ? other(tally.team) : game.hammer, turn:0, stones:[]};
}

export function encode(game) {
  return {ruleset:RULESET, shots:game.log.map(s=>({...s})), advanced:game.end===2};
}

export function decode(data) {
  if (!data || data.ruleset !== RULESET || !Array.isArray(data.shots) || data.shots.length>12 ||
      typeof data.advanced !== 'boolean' || data.shots.some(s => !validShot(s)) ||
      (data.advanced && data.shots.length<6) || (!data.advanced && data.shots.length>6))
    throw Error('棋谱格式或规则版本无效');
  let game = fresh();
  for (const shot of data.shots) {
    if (game.turn===6) game = nextEnd(game);
    game = submit(game,shot).next;
  }
  if (data.advanced && game.end === 1) game = nextEnd(game);
  return game;
}

export function aimAt(x,y) {
  return bound(Math.round(Math.atan2(y, Math.max(.1,x-ICE.launch))*180/Math.PI*2)/2,-18,18);
}
function stoneValue(stones, team) {
  const tally = score(stones);
  let value = (tally.team === team ? 1 : -1)*tally.points*6;
  for (const s of stones) {
    const d = polarDistance(s), sign = s.team===team ? 1 : -1;
    value += sign * (inHouse(s) ? 1.8/(.24+d) : .08);
  }
  return value;
}

export function chooseShot(game) {
  const team = sideToPlay(game), candidates = [], targets = new Set();
  const add = (label, angle, power, spin=0) => {
    const shot={angle:bound(Math.round(angle*2)/2,-18,18),power:bound(Math.round(power),0,100),spin};
    const key = JSON.stringify(shot);
    if (!targets.has(key)) {candidates.push({label,shot}); targets.add(key);}
  };
  for (const s of game.stones.filter(s=>s.team!==team && inHouse(s))) {
    const angle = aimAt(s.x,s.y);
    for (const extra of [0,1,-1,2,-2]) for (const p of [64,83,100]) add('击打',angle+extra,p);
  }
  for (const turn of [0,1,-1]) for (const angle of [-6,-3,0,3,6]) {
    for (const power of [39,43,46]) add('靠营',angle-turn*4,power,turn);
  }
  const own = game.stones.filter(s=>s.team===team && inHouse(s));
  for (const s of own) add('守卫',aimAt(s.x,s.y),25);
  let best = null;
  for (const candidate of candidates) {
    const out = simulate(game.stones,team,candidate.shot,'candidate');
    const lying = out.stones.find(s=>s.id==='candidate');
    let value = stoneValue(out.stones,team);
    if (candidate.label==='守卫' && lying && !inHouse(lying) && game.turn<5) {
      for (const protectedStone of own) {
        if (Math.abs(aimAt(lying.x,lying.y)-aimAt(protectedStone.x,protectedStone.y))<2) value+=2.4;
      }
    }
    if (!best || value>best.value+EPS) best={...candidate,value};
  }
  return {...best,count:candidates.length};
}
