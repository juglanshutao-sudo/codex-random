export const COURSES={'363':[3,6,3],'333':[3,3,3],practice:[6]};
export const LABELS={'363':'3–6–3','333':'3–3–3',practice:'六杯练习'};
export const HAND={L:'左手',R:'右手'};
export const geometry=n=>n===3 ? [[0,0],[1,0],[0,1]] : [[0,0],[1,0],[2,0],[0,1],[1,1],[0,2]];
export const home=n=>n===3?0:1;
export function supports(n,k){
  const [x,y]=geometry(n)[k];
  if(!y)return [];
  return geometry(n).flatMap(([u,v],i)=>v===y-1&&(u===x||u===x+1)?[i]:[]);
}
export function covered(pile,k){return pile.some((v,i)=>v>0&&supports(pile.length,i).includes(k));}
export function setup(mode='363',lead='L'){
  if(!Object.hasOwn(COURSES,mode)||!Object.hasOwn(HAND,lead))throw Error('赛道或领手无效');
  const order=COURSES[mode].map((_,i)=>i);
  return {mode,lead,order:lead==='L'?order:order.reverse(),step:0,phase:'ready',
    piles:COURSES[mode].map(n=>Array.from({length:n},(_,i)=>i===home(n)?n:0)),
    hands:{L:0,R:0},trace:{L:null,R:null},fall:null,drops:[],splits:[],finish:null,last:0,
    message:'选择赛道，按下并松开起跑键。'};
}
export const active=s=>s.order[s.step];
export function count(s){return s.piles.flat().reduce((a,b)=>a+b,0)+s.hands.L+s.hands.R+(s.fall?1:0);}
function advance(s,t){
  if(s.hands.L||s.hands.R||s.fall)return;
  const i=active(s),p=s.piles[i];
  if(!(s.phase==='up'?p.every(v=>v===1):p[home(p.length)]===p.length))return;
  s.splits.push({station:i,phase:s.phase,t});s.step++;
  if(s.step===s.order.length){
    s.step=0;s.phase=s.phase==='up'?'down':'stop';
    s.message=s.phase==='down'?'全部搭完！回到起点站，先收最高的杯。':'三角位已收齐，双手已空。按停表键。';
  }else{s.message='本站完成，转到 '+(active(s)+1)+' 号站。';}
}
export function act(s,e){
  if(!Number.isFinite(e.t)||e.t<s.last)throw Error('动作时间逆序');
  const say=m=>(s.message=m,s);
  s.last=e.t;
  if(e.type==='start'){if(s.phase==='ready'){s.phase='up';return say('搭叠开始。从本站的嵌套杯列抓杯。');}return s;}
  if(e.type==='stop'){if(s.phase==='stop'&&!s.hands.L&&!s.hands.R&&!s.fall){s.phase='done';s.finish=e.t;return say('冲线完成。成绩与输入回放已记录。');}return say('收完所有站并松开杯子后才能停表。');}
  if(!['up','down'].includes(s.phase))return s;
  if(e.type==='recover'){
    if(!s.fall)return say('垫外没有落杯。');
    const f=s.fall;s.hands[f.hand]++;s.trace[f.hand]={station:f.station,slot:f.slot,t:e.t};
    s.drops.at(-1).recovered=e.t;s.fall=null;return say(HAND[f.hand]+'已找回落杯，继续本站。');
  }
  if(e.type!=='touch'||!Object.hasOwn(HAND,e.hand)||!Number.isInteger(e.station)||!s.piles[e.station]||!Number.isInteger(e.slot)||e.slot<0||e.slot>=s.piles[e.station].length||![1,2,3].includes(e.qty))return say('动作参数无效。');
  if(s.fall)return say('先回收垫外的杯子，计时仍在继续。');
  const {hand,station,slot}=e,pile=s.piles[station], n=pile.length,holding=s.hands[hand];
  s.trace[hand]={station,slot,t:e.t};
  function slip(reason){
    s.hands[hand]--;s.fall={station,slot,hand,t:e.t,reason};s.drops.push({...s.fall,recovered:null});
    return say(reason+'，一只杯滑出了桌垫。');
  }
  if(station!==active(s))return holding?slip('跨站松杯'):say('轮到 '+(active(s)+1)+' 号站。本站完成后再换站。');
  if(e.off&&holding)return slip('松手偏出定位圈');
  if(e.off)return say('手已离开定位圈，本次没有抓杯。');
  if(s.phase==='up'){
    if(holding){
      if(slot===home(n)&&pile[slot]>1){
        pile[slot]+=holding;s.hands[hand]=0;
        return say(HAND[hand]+'把整组退回原列，可以重新分杯。');
      }
      if(pile[slot])return slip('落点已有杯');
      const needed=supports(n,slot);
      if(!needed.every(i=>pile[i]===1))return slip('下方 '+needed.map(i=>i+1).join('、')+' 位须各有一只承托杯');
      pile[slot]++;s.hands[hand]--;say(HAND[hand]+'放下一只杯。');
    }else{
      if(!pile[slot])return say('这里是空位。可从有杯的位置抓取。');
      if(covered(pile,slot))return say('这只杯正在承托上层，无法先抽走。');
      if(pile[slot]<e.qty)return say('杯数不足，调小抓取数量。');
      pile[slot]-=e.qty;s.hands[hand]+=e.qty;say(HAND[hand]+'抓起 '+e.qty+' 只。');
    }
  }else if(slot===home(n)){
    if(!holding)return say('这是收杯位。先从最上层取杯。');
    if(covered(pile,slot))return say('收杯位仍承托上层。先移开上面的杯。');
    pile[slot]+=holding;s.hands[hand]=0;say(HAND[hand]+'将 '+holding+' 只套回收杯位。');
  }else{
    if(!pile[slot])return say('这里是空位，先取仍在桌面的杯。');
    if(covered(pile,slot))return say('这只杯承托着上层。先取上面的杯。');
    s.hands[hand]+=pile[slot];pile[slot]=0;say(HAND[hand]+'收起一只杯。');
  }
  advance(s,e.t);return s;
}
export function replay(record,until=Infinity){
  const state=setup(record.mode,record.lead);
  for(const event of record.events){if(event.t>until)break;act(state,event);}
  return state;
}
export function tactic(s){
  if(s.fall)return {type:'recover'};
  if(s.phase==='ready'||s.phase==='stop')return {type:s.phase==='ready'?'start':'stop'};
  if(!['up','down'].includes(s.phase))return null;
  const station=active(s),p=s.piles[station],n=p.length,base=home(n);
  const h=s.lead,other=h==='L'?'R':'L';
  const move=(hand,slot,qty=1)=>({type:'touch',hand,station,slot,qty});
  if(s.phase==='down'){
    const slot=p.findLastIndex((v,i)=>v&&i!==base&&!covered(p,i));
    if(slot<0)return move(s.hands[h]?h:other,base);
    return move(s.hands[h]<=s.hands[other]?h:other,slot);
  }
  if(p[base]>1){
    const empty=[h,other].find(a=>!s.hands[a]);
    if(empty)return move(empty,base,Math.min(n===3?1:3,p[base]-1));
  }
  const slot=p.findIndex((v,i)=>!v&&supports(n,i).every(j=>p[j]===1));
  if(slot>=0){
    const holder=[h,other].find(a=>s.hands[a]>0);
    if(holder)return move(holder,slot);
  }
  // All holding positions can be rebuilt from singleton cups; no destructive undo.
  if(p[base]>1&&s.hands[h]&&s.hands[other])return move(h,base);
  const source=p.findIndex((v,i)=>v&&!covered(p,i)&&v>1);
  if(source>=0)return move(h,source,Math.min(3,p[source]-1));
  return null;
}
