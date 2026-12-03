(function(global){
'use strict';
const navy=1, coral=2, axes=[[1,0],[0,1],[1,1],[1,-1]];
const xy=(x,y)=>x>=0&&x<8&&y>=0&&y<8?y*8+x:-1;
const at=(p,dx,dy,n=1)=>xy(p%8+dx*n,Math.floor(p/8)+dy*n);
const coord=p=>'abcdefgh'[p%8]+(8-Math.floor(p/8));
const square=name=>xy('abcdefgh'.indexOf(name[0]),8-Number(name[1]));
const lines=Array.from({length:64},(_,p)=>axes.map(([x,y])=>{
 let a=p;while(at(a,-x,-y)>=0)a=at(a,-x,-y);
 let row=[];while(a>=0){row.push(a);a=at(a,x,y)}return row;
}));
function setup(blue,red,mark='d4',turn=1,rights=[true,true]){
 const board=Array(64).fill(0);
 for(const [k,set] of [[navy,blue],[coral,red]])for(const n of set.split(' ').filter(Boolean))board[square(n)]=k;
 return {board,mark:square(mark),turn,rights:[...rights]};
}
const initial=()=>setup('b8 c8 d8 e8 f8 g8 b1 c1 d1 e1 f1 g1','a7 a6 a5 a4 a3 a2 h7 h6 h5 h4 h3 h2');
function count(s,p,i){return lines[p][i].reduce((a,k)=>a+Number(Boolean(s.board[k])||k===s.mark),0)}
function moves(s,p){
 if(s.board[p]!==s.turn)return [];
 const result=[];
 for(const [i,[dx,dy]] of axes.entries()){
  const n=count(s,p,i);
  for(const sign of [-1,1]){
   const x=dx*sign,y=dy*sign,target=at(p,x,y,n);
   if(target<0||target===s.mark||s.board[target]===s.turn)continue;
   let clear=true;
   for(let h=1;h<n;h++)if(s.board[at(p,x,y,h)]===3-s.turn){clear=false;break}
   if(clear)result.push({from:p,to:target,axis:i,n});
  }
 }return result;
}
function all(s){let out=[];for(let p=0;p<64;p++)if(s.board[p]===s.turn)out.push(...moves(s,p));return out}
function advance(s,m,shift=false){
 const board=s.board.slice(),rights=s.rights.slice();board[m.to]=s.turn;board[m.from]=0;
 if(shift)rights[s.turn-1]=false;
 return {board,rights,turn:3-s.turn,mark:shift?m.from:s.mark};
}
function groups(s,side){
 const cells=new Set();for(let p=0;p<64;p++)if(s.board[p]===side)cells.add(p);
 const sizes=[];while(cells.size){
  const first=cells.values().next().value;cells.delete(first);
  let size=1,queue=[first];
  while(queue.length){let p=queue.pop();for(const [dx,dy] of axes)for(const sign of [-1,1]){
   let k=at(p,sign*dx,sign*dy);if(cells.delete(k)){queue.push(k);size++}
  }}sizes.push(size);
 }return sizes.sort((a,b)=>b-a);
}
const key=s=>s.board.join('')+'|'+s.turn+'|'+s.mark+'|'+s.rights.map(Number).join('');
function outcome(s,repetitions=0){
 const a=groups(s,1).length===1,b=groups(s,2).length===1;
 if(a&&b)return {winner:0,why:'同时合队'};
 if(a||b)return {winner:a?1:2,why:'八邻合队'};
 if(repetitions>=3)return {winner:0,why:'三次同局'};
 if(!all(s).length)return {winner:3-s.turn,why:'无合法着'};
 return null;
}
const api={axes,xy,at,coord,square,lines,setup,initial,count,moves,all,advance,groups,key,outcome};
if(typeof module!=='undefined')module.exports=api;global.Tide=api;
})(globalThis);
