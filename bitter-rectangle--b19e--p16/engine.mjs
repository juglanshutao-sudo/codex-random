export const MAX_ROWS = 6;
export const MAX_COLS = 8;
export const levels = [
  {name:'First Batch', rows:[5,5,5],note:'The opening bar',tag:'01'},
  {name:'Twin Strips', rows:[6,6],note:'Two-row endgames',tag:'02'},
  {name:'Mirror Cut', rows:[4,4,4,4],note:'The square mirror',tag:'03'},
  {name:'Broken Corner', rows:[6,6,4,2],note:'An uneven edge',tag:'04'},
  {name:'Long Temper', rows:[7,7,7,7,7],note:'A deeper opening',tag:'05'},
  {name:'The Last Box', rows:[8,8,7,6,5,3],note:'A six-row finale',tag:'06'}
];
export const size = rows => rows.reduce((total,x)=>total+x,0);
export const coord = ([r,c]) => String.fromCharCode(65+c)+(r+1);
export const key = rows => rows.join('');
export function valid(rows){
  return Array.isArray(rows) && rows.length>0 && rows.length<=MAX_ROWS &&
    rows.every((n,i)=>Number.isInteger(n)&&n>=1&&n<=MAX_COLS&&(!i||n<=rows[i-1]));
}
export function safeMoves(rows){
  const moves=[];
  for(let r=0;r<rows.length;r++) for(let c=r===0?1:0;c<rows[r];c++) moves.push([r,c]);
  return moves;
}
export function bite(rows,[r,c]){
  if(!Number.isInteger(r)||!Number.isInteger(c)||r<0||r>=rows.length||c<0||c>=rows[r]) throw Error('Bite outside the bar');
  return rows.map((n,i)=>i<r?n:Math.min(n,c)).filter(n=>n>0);
}
export function transpose(rows){
  return Array.from({length:rows[0]},(_,c)=>rows.filter(n=>n>c).length);
}
const memo=new Map();
function result(rows){
  const code=key(rows), mirror=key(transpose(rows)), canon=code<mirror?code:mirror;
  if(memo.has(canon)) return memo.get(canon);
  let win=false, plies=0;
  for(const m of safeMoves(rows)){
    const next=result(bite(rows,m)), distance=1+next.plies;
    if(!next.win){
      if(!win||distance<plies) plies=distance;
      win=true;
    } else if(!win&&distance>plies) plies=distance;
  }
  const answer={win,plies};
  memo.set(canon,answer);
  return answer;
}
export function analyze(rows){
  if(!valid(rows)) throw Error('Board must fit 1–8 columns and 1–6 non-increasing rows');
  const here=result(rows);
  const move=safeMoves(rows).find(m=>{
    const child=result(bite(rows,m));
    return child.win!==here.win && here.plies===child.plies+1;
  })??null;
  return {...here,move};
}
// Every winning node supplies one witness. Each losing node covers every safe reply.
export function strategy(rows){
  const nodes={};
  function visit(position){
    const id=key(position);
    if(nodes[id]) return;
    const {win,move}=analyze(position);
    const edges=(win?[move]:safeMoves(position)).map(m=>({move:m,to:key(bite(position,m))}));
    nodes[id]={win,edges};
    edges.forEach(edge=>visit(bite(position,edge.move)));
  }
  visit(rows);
  return {format:'bitter-strategy/1',root:key(rows),rows,nodes};
}
export function replay(rows,moves){
  if(!valid(rows)||!Array.isArray(moves)||moves.length>MAX_ROWS*MAX_COLS) throw Error('Invalid record');
  const frames=[rows];
  for(const m of moves){
    const prev=frames.at(-1);
    if(size(prev)<=1||!Array.isArray(m)||m.length!==2)throw Error('Move after terminal position or malformed move');
    frames.push(bite(prev,m));
  }
  return frames;
}
