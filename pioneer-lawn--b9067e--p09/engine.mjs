// Deterministic lawn puzzle. Board coordinates are zero-based cell numbers internally.
export const WIDTH=9, HEIGHT=7, BALLS=['蓝球','红球','黄球','黑球'], TAGS=['B','R','Y','K'];
export function cell(name){
  if(typeof name!=='string' || !/^[A-I][1-7]$/.test(name)) throw Error('无效坐标');
  return name.charCodeAt(0)-65+(Number(name[1])-1)*WIDTH;
}
export const coord=p=>String.fromCharCode(65+p%WIDTH)+(1+Math.floor(p/WIDTH));
const xy=p=>[p%WIDTH,Math.floor(p/WIDTH)];
export function distance(p,q){const [a,b]=xy(p), [c,d]=xy(q); return Math.abs(a-c)+Math.abs(b-d);}
export function opening(level){
  return {balls:level.balls.map(cell),hoops:level.hoops.map(pair=>pair.map(cell)),score:0,dead:0,target:null,phase:'shot',strokes:0,credit:1,reason:''};
}
export function live(s,i){return i>0 && i<4 && !(s.dead & (1<<i));}
export function reach(s,i){return live(s,i)&&distance(s.balls[0],s.balls[i])<=2;}
export function gate(s){
  const g=s.hoops[s.score]; if(!g) return 'none';
  if(s.balls[0]===g[0]) return s.balls.slice(1).includes(g[1])?'blocked':'forward';
  if(s.balls[0]===g[1]) return 'reverse';
  return 'none';
}
function axial(p,steps){
  const [x,y]=xy(p), cells=[];
  for(const n of steps) for(const [dx,dy] of [[0,-n],[n,0],[0,n],[-n,0]]){
    const col=x+dx,row=y+dy;
    if(col>=0&&col<WIDTH&&row>=0&&row<HEIGHT) cells.push(row*WIDTH+col);
  }
  return cells;
}
export function landings(s,role,other=null){
  if(s.phase!=='croquet') return [];
  const fixed=s.balls.filter((_,i)=>i!==0&&i!==s.target);
  return axial(s.balls[s.target],role==='blue'?[1]:[1,3]).filter(p=>!fixed.includes(p)&&p!==other);
}
function finish(s,reason){s.phase='lost';s.credit=0;s.reason=reason;}
function settle(s){
  if(s.score===s.hoops.length){s.phase='won';s.credit=0;return s;}
  if(![1,2,3].some(i=>reach(s,i)) && gate(s)!=='forward'){
    const where=coord(s.balls[0]), door=coord(s.hoops[s.score][0]);
    const issue=gate(s)==='blocked'?'出口被球占住':gate(s)==='reverse'?'位于门的背面':'未到入口 '+door;
    finish(s,where+' 两步内没有可借活球，'+issue+'。');
  }
  return s;
}
export function play(old,a){
  if(!a||typeof a!=='object'||!['shot','croquet'].includes(old.phase)) throw Error('当前无法击球');
  const s={...old,balls:old.balls.slice()};
  if(a.kind==='end'){finish(s,'球手主动交棒。');return s;}
  if(a.kind==='hit'){
    if(s.phase!=='shot'||!Number.isInteger(a.ball)||![1,2,3].includes(a.ball)||!reach(s,a.ball)) throw Error('只能碰两步内的活球');
    s.target=a.ball; s.balls[0]=s.balls[a.ball]; s.phase='croquet';s.credit=0;s.strokes++;return s;
  }
  if(a.kind==='split'){
    if(s.phase!=='croquet'||!landings(s,'blue').includes(a.blue)||!landings(s,'other',a.blue).includes(a.other)) throw Error('落点冲突、越界或超出杆法');
    s.balls[0]=a.blue;s.balls[s.target]=a.other;s.dead|=1<<s.target;s.target=null;s.phase='shot';s.strokes++;s.credit=1;return settle(s);
  }
  if(a.kind==='gate'){
    if(s.phase!=='shot') throw Error('须先完成贴球击球');
    const side=gate(s);
    if(side==='reverse'){
      s.strokes++;finish(s,'从出口逆穿，未得门分，本杆用尽。');return s;
    }
    if(side!=='forward') throw Error(side==='blocked'?'出口被占用':'蓝球须在本门入口');
    s.balls[0]=s.hoops[s.score][1];s.score++;s.dead=0;s.credit=1;s.strokes++;return settle(s);
  }
  throw Error('未知动作');
}
export function describe(a,old){
  if(a.kind==='hit')return '碰'+BALLS[a.ball]+' · '+coord(old.balls[a.ball]);
  if(a.kind==='split')return '分送 · 蓝 '+coord(a.blue)+' / '+BALLS[old.target][0]+' '+coord(a.other);
  if(a.kind==='gate')return (gate(old)==='reverse'?'逆穿':'过门')+' '+(old.score+1)+' · '+old.hoops[old.score].map(coord).join(' → ');
  return '交棒';
}
export function replay(level,actions){
  if(!Array.isArray(actions)||actions.length>64) throw Error('球谱长度无效');
  const states=[opening(level)];
  for(const a of actions) states.push(play(states.at(-1),a));
  return states;
}
