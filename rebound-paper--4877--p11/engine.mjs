// Coordinates run left to right, with goals outside x=0 and x=10.
export const DIRS = [
  [-1,-1,'↖','Q','左上'], [0,-1,'↑','W','上'], [1,-1,'↗','E','右上'],
  [-1,0,'←','A','左'], [1,0,'→','D','右'],
  [-1,1,'↙','Z','左下'], [0,1,'↓','X','下'], [1,1,'↘','C','右下']
];
export const id = (x,y) => (x+1)*9+y;
export const xy = p => [Math.floor(p/9)-1, p%9];
export const center = id(5,4);
export const pointName = p => { const [x,y]=xy(p); return x<0?'西门':x>10?'东门':String.fromCharCode(65+x)+(y+1); };
export const key = (p,q) => Math.min(p,q)*128+Math.max(p,q);
const inside = (x,y) => x>=0 && x<=10 && y>=0 && y<=8;
const goal = (x,y) => (x===-1||x===11) && y>=3 && y<=5;
const perimeter = (x,y) => y===0 || y===8 || ((x===0||x===10)&&y!==4);
function onWall(x,y,q,r) {
  if (y===r && (y===0 || y===8)) return true;
  if (x===q && (x===0 || x===10)) return Math.min(y,r)<3 || Math.max(y,r)>5;
  if (goal(q,r)) return y<3 || y>5 || (r===y && y!==4);
  return false;
}
export const adjacent = new Map();
for (let x=0;x<=10;x++) for (let y=0;y<=8;y++) {
  const edges=[];
  for(let d=0;d<8;d++) {
    const q=x+DIRS[d][0],r=y+DIRS[d][1];
    if((inside(q,r)||goal(q,r))&&!onWall(x,y,q,r)) edges.push({d,to:id(q,r),edge:key(id(x,y),id(q,r))});
  }
  adjacent.set(id(x,y),edges);
}
const walls=new Set([...adjacent.keys()].filter(p=>perimeter(...xy(p))));
export function start() {
  return {p:center, turn:0, seen:new Set([...walls,center]), used:new Set(), result:null};
}
export const legal = s => s.result?[]:(adjacent.get(s.p)||[]).filter(m=>!s.used.has(m.edge));
export function play(s,d) {
  const move=legal(s).find(m=>m.d===d);
  if(!move) throw new RangeError('该方向已封闭，或比赛已结束。');
  const p=move.to, bounce=s.seen.has(p);
  const next={p,turn:bounce?s.turn:1-s.turn,seen:new Set(s.seen).add(p),used:new Set(s.used).add(move.edge),result:null};
  const [x,y]=xy(p);
  if(goal(x,y)) {
    const winner=x===11?0:1;
    next.result={winner,reason:winner===s.turn?'goal':'own'};
  } else if(!legal(next).length) next.result={winner:1-next.turn,reason:'stuck'};
  return next;
}
export function rebuild(dirs,count=dirs.length) {
  let s=start();
  for(const d of dirs.slice(0,count)) s=play(s,d);
  return s;
}
export function rng(seed) {
  let a=seed>>>0;
  return ()=>{a=(a+0x6D2B79F5)>>>0;let z=Math.imul(a^(a>>>15),a|1);z^=z+Math.imul(z^(z>>>7),z|61);return ((z^(z>>>14))>>>0)/4294967296;};
}
