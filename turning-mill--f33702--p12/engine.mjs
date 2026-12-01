/* Turning Mill. Ring indices run clockwise from the north-west corner. */
export const rings = ["Outer", "Middle", "Inner"];
export const sides = ["Ivory", "Cinder"];
export const bearings = ["NW", "N", "NE", "E", "SE", "S", "SW", "W"];
export const pointName = n => rings[n >> 3] + " " + bearings[n % 8];
export const count = (s, side) => s.board.filter(v => v === side).length;
export const lines = [];
for (let r = 0; r < 3; r++)
  for (let k = 0; k < 8; k += 2)
    lines.push([k, (k+1)%8, (k+2)%8].map(i => r*8+i));
for (let k = 1; k < 8; k += 2) lines.push([k,k+8,k+16]);
export const neighbors = Array.from({length:24}, (_,n) => {
  const r = n >> 3, k = n%8, list = [r*8+(k+7)%8, r*8+(k+1)%8];
  if (k%2 && r > 0) list.push(n-8);
  if (k%2 && r < 2) list.push(n+8);
  return list;
});
export const mills = (board, p) => lines.map((line,id) => line.every(n=>board[n]===p) ? id : -1).filter(id=>id>=0);
export const positionKey = s => [s.board.map(v=>v===null?".":v).join(""), s.player, ...s.hand, ...s.tokens].join("/");
export function position(ivory=[], cinder=[], hand=[0,0], tokens=[2,2], player=0) {
  const board = Array(24).fill(null);
  [ivory,cinder].forEach((stones,p) => stones.forEach(n => {
    if (!Number.isInteger(n) || n<0 || n>23 || board[n]!==null) throw Error("Invalid point");
    board[n]=p;
  }));
  const s = {board, hand:[...hand],tokens:[...tokens],player, pending:false, newMills:[], turns:0,
    quiet:0, result:null, repetitions:{}};
  s.repetitions[positionKey(s)]=1;
  return s;
}
export const fresh = () => position([],[],[9,9]);
export function rotated(board,ring,dir) {
  const next=board.slice(), base=ring*8;
  for(let k=0;k<8;k++) next[base+(k+dir+8)%8]=board[base+k];
  return next;
}
export function targets(s) {
  const enemy=1-s.player, protectedNodes=new Set(mills(s.board,enemy).flatMap(id=>lines[id]));
  const all=s.board.flatMap((v,n)=>v===enemy ? [n] : []);
  const loose=all.filter(n=>!protectedNodes.has(n));
  return loose.length?loose:all;
}
export function legal(s) {
  if(s.result) return [];
  if(s.pending) return targets(s).map(to=>({type:"take",to}));
  const empty=s.board.flatMap((v,n)=>v===null?[n]:[]);
  if(s.hand[s.player]>0) return empty.map(to=>({type:"place",to}));
  const list=[];
  const flying=count(s,s.player)===3;
  s.board.forEach((v,from)=>{
    if(v!==s.player) return;
    for(const to of flying?empty:neighbors[from])
      if(s.board[to]===null) list.push({type:"move",from,to});
  });
  if(s.tokens[s.player]>0 && !s.hand.some(Boolean))
    for(let ring=0;ring<3;ring++) {
      const pieces=s.board.slice(ring*8,ring*8+8);
      if(pieces.every(v=>v===pieces[0])) continue;
      for(const dir of [-1,1]) list.push({type:"spin",ring,dir});
    }
  return list;
}
export function actionKey(a) {
  if(!a || typeof a!=="object") return "";
  if(a.type==="spin") return JSON.stringify([a.type,a.ring,a.dir]);
  if(a.type==="move") return JSON.stringify([a.type,a.from,a.to]);
  return JSON.stringify([a.type,a.to]);
}
export function notation(a) {
  switch(a.type) {
    case "spin": return rings[a.ring]+" ring "+(a.dir===1?"clockwise":"counterclockwise");
    case "take": return "Take "+pointName(a.to);
    case "move": return pointName(a.from)+" → "+pointName(a.to);
    default: return "Place on "+pointName(a.to);
  }
}
function finish(s) {
  const mover=s.player;
  s.player=1-mover;
  s.turns++;
  if(count(s,s.player)+s.hand[s.player]<3) s.result={winner:mover,reason:"Two stones left"};
  else if(!legal(s).length) s.result={winner:mover,reason:"No legal action"};
  else {
    const key=positionKey(s);
    s.repetitions[key]=(s.repetitions[key]||0)+1;
    if(s.repetitions[key]>=3) s.result={winner:null,reason:"Threefold repetition"};
    else if(s.quiet>=80) s.result={winner:null,reason:"80 quiet turns"};
  }
  return s;
}
/* Internal successor used by search only with moves from legal(). */
function advance(s,a) {
  const n={...s, board:s.board.slice(), hand:s.hand.slice(), tokens:s.tokens.slice(), repetitions:{...s.repetitions},newMills:[]};
  const p=n.player;
  if(a.type==="take") {
    n.board[a.to]=null;
    n.pending=false;
    n.quiet=0;
    return finish(n);
  }
  const old=mills(n.board,p);
  if(a.type==="spin") {n.board=rotated(n.board,a.ring,a.dir);n.tokens[p]--;}
  else {
    if(a.type==="move") n.board[a.from]=null;
    else n.hand[p]--;
    n.board[a.to]=p;
  }
  n.quiet=a.type==="place"?0:n.quiet+1;
  n.newMills=mills(n.board,p).filter(id=>!old.includes(id));
  if(n.newMills.length && count(n,1-p)) {n.pending=true;return n;}
  return finish(n);
}
export function play(s,action) {
  const key=actionKey(action);
  const a=legal(s).find(candidate=>actionKey(candidate)===key);
  if(!a) throw Error("Illegal action");
  return advance(s,a);
}
function hash(str) {
  let h=2166136261;
  for(let i=0;i<str.length;i++) h=Math.imul(h^str.charCodeAt(i),16777619);
  return h>>>0;
}
function evaluate(s,p) {
  if(s.result) return s.result.winner===null?0:s.result.winner===p?1e5:-1e5;
  let v=0;
  for(const side of [0,1]) {
    const sign=side===p?1:-1;
    v+=sign*((count(s,side)+s.hand[side])*95+s.tokens[side]*5);
    for(const line of lines) {
      const cells=line.map(n=>s.board[n]);
      if(cells.includes(1-side)) continue;
      v+=sign*[0,1,12,20][cells.filter(n=>n===side).length];
    }
    s.board.forEach((stone,n)=>{
      if(stone===side) v+=sign*(neighbors[n].filter(k=>s.board[k]===null).length+neighbors[n].length);
    });
  }
  return v;
}
function turns(s) {
  return legal(s).flatMap(a=>{
    const after=advance(s,a);
    if(!after.pending) return [{a,after}];
    return legal(after).map(take=>({a,after:advance(after,take)}));
  });
}
/* Select one legal action. Complete a capture before evaluating a turn. */
export function bot(s,seed=1) {
  const p=s.player;
  let best=-Infinity, choice=null;
  for(const {a,after} of turns(s)) {
    let value=evaluate(after,p);
    if(!after.result) {
      let reply=Infinity;
      for(const opponent of turns(after)) reply=Math.min(reply,evaluate(opponent.after,p));
      if(Number.isFinite(reply)) value=.15*value+.85*reply;
    }
    const tie=hash(seed+":"+positionKey(s)+":"+actionKey(a))/4294967296;
    if(value+tie*.001>best) { best=value+tie*.001;choice=a; }
  }
  return choice;
}
export const challenges=[
  {id:"north",name:"The North Gate",goal:"Turn one ring to close a mill across the north spoke, then capture a stone.",target:12,
   start:()=>position([1,17,8,4,20],[0,3,6,9,18,22],[0,0],[1,1])},
  {id:"twin",name:"Twin Spokes",goal:"Close two mills with a single ring turn. Both lines must be new. Then take your one capture.",double:true,
   start:()=>position([1,3,8,10,17,19],[7,9,11,12,14,21],[0,0],[1,1])},
  {id:"guard",name:"The Last Outsider",goal:"Turn a ring to close the west spoke. Identify the only cinder stone outside a protected mill.",target:15,
   start:()=>position([7,15,22,18,13],[0,1,2,11],[0,0],[1,0])}
];
export function starting(id) {
  if(id==="match") return fresh();
  const c=challenges.find(item=>item.id===id);
  if(!c) throw Error("Unknown starting position");
  return c.start();
}
export function record(start,seed,actions) {return {format:"turning-mill/1",start,seed,actions};}
export function replay(r) {
  if(!r || r.format!=="turning-mill/1" || !Array.isArray(r.actions) || r.actions.length>2048 ||
    !Number.isInteger(r.seed) || r.seed<0 || r.seed>4294967295) throw Error("Invalid replay");
  let s=starting(r.start);
  for(const [i,a] of r.actions.entries()) {
    try{s=play(s,a);}catch{throw Error("Illegal action at step "+(i+1));}
  }
  return s;
}
/** A bounded counterfactual audit of the first turn in a built-in study. */
export function studyProof(id) {
  const challenge=challenges.find(c=>c.id===id);
  if(!challenge) throw Error("Unknown study");
  const initial=challenge.start();
  const variants=legal(initial).map(action=>{
    const after=play(initial,action);
    return {action,newMills:after.newMills,targets:after.pending?targets(after):[],
      meetsGoal:action.type==="spin" && (challenge.double?after.newMills.length>=2:after.newMills.includes(challenge.target))};
  });
  const slides=variants.filter(v=>v.action.type==="move");
  return {rotations:variants.filter(v=>v.action.type==="spin"),slideCount:slides.length,
    millFormingSlides:slides.filter(v=>v.newMills.length>0).length};
}
export function lineName(id) {
  const edges=["north","east","south","west"];
  return id<12?rings[Math.floor(id/4)]+" "+edges[id%4]+" edge":edges[id-12]+" spoke";
}
