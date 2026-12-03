/* Both the offline browser and Node CLI use this beat transaction. */
(function (root) {
  'use strict';
  const stations = {L:'左台', C:'台心', R:'右台', P:'候场', T:'转台'};
  const track = {L:['P','C'], C:['L','T','R'], R:['C'], P:['L','T'], T:['P','C']};
  const crews = ['铜组', '绒组'];
  const faces = [['雨棚','楼梯'], ['店窗','月窗']];
  const plots = [
    {id:'half-turn', name:'雨棚之后', go:'“铺子该打烊了。”', aim:'把候场的雨棚推上转台，翻出楼梯，送到台心。绒组的店窗须留在右台收场。', start:['P',0,'R',0], end:['C',1,'R',0], limit:3, quiet:[], actor:{}},
    {id:'crossing', name:'街角错身', go:'“我们在街角碰面。”', aim:'雨棚与店窗互换左右台。给窄道留出一条去路，保持两块景片正面朝外。', start:['L',0,'R',0], end:['R',0,'L',0], limit:4, quiet:[], actor:{}},
    {id:'lights-up', name:'第六拍亮灯', go:'“听——楼上有人。”', aim:'面包铺变为月下楼梯间。首拍台词贴近耳语，第三拍演员走左台，第六拍楼梯与月窗要同时就位。', start:['L',0,'R',0], end:['C',1,'R',1], limit:6, quiet:[1], actor:{3:'L'}}
  ];
  function mark(action) {return action==='hold'?'原位候令':action==='flip'?'翻面':'推至'+stations[action];}
  function actions(s, i) {
    return ['hold', ...track[s[2*i]], 'flip'];
  }
  function advance(p, s, beat, cmd) {
    if (!Number.isInteger(beat) || beat<1 || beat>p.limit) return {code:'deadline',message:'亮灯时限已到。撤回一拍可继续改谱。'};
    if (!Array.isArray(cmd) || cmd.length!==2) return {code:'format',message:'每拍需要两组指令。'};
    const next = s.slice();
    for (let i=0;i<2;i++) {
      const action=cmd[i], from=s[2*i];
      if(action==='hold') continue;
      if(action==='flip'){
        if(from!=='T') return {code:'clearance',message:crews[i]+'在'+stations[from]+'没有翻面净空。先推到转台。'};
        next[2*i+1]=1-s[2*i+1];
      }else{
        if(!track[from].includes(action)) return {code:'track',message:crews[i]+'只能沿实线推到相邻站位。'};
        next[2*i]=action;
      }
      if(p.quiet.includes(beat) && (i===0 || action==='flip')) return {code:'noise',message:'静默拍。'+(action==='flip'?'翻面锁扣会响。':crews[i]+'的铜轮会响。')+'绒轮可静推。'};
    }
    if (next[0]===next[2]) return {code:'occupied',message:'两车同时占用'+stations[next[0]]+'。为其中一组另选站位。'};
    if (next[0]===s[2] && next[2]===s[0]) return {code:'swap',message:'两车在同一段轨道迎面对穿。绕行或错开一拍。'};
    const blocked=p.actor[beat];
    if (blocked && [s[0],s[2],next[0],next[2]].includes(blocked)) return {code:'actor',message:'演员这一整拍占用'+stations[blocked]+'。两车都须提前离开并避开该站。'};
    return {state:next};
  }
  function wins(p,s){return s.every((x,i)=>p.end[i]===x);}
  function explain(p,before,after,beat,cmd) {
    const actions = cmd.map((a,i)=>{
      const j=2*i;
      if(a==='hold') return crews[i]+'守'+stations[before[j]];
      if(a==='flip') return crews[i]+'在转台翻出'+faces[i][after[j+1]];
      return crews[i]+'由'+stations[before[j]]+'推至'+stations[after[j]];
    });
    const notes=[];
    if(p.quiet.includes(beat)) notes.push('静默通过');
    if(p.actor[beat]) notes.push(stations[p.actor[beat]]+'留给演员');
    if(after[0]===before[2] || after[2]===before[0]) notes.push('接续占用腾出的站位');
    return {actions,notes};
  }
  function replay(p,commands){
    if(!Array.isArray(commands))return {error:{code:'format',message:'解谱应为逐拍指令数组。'},beat:0,history:[]};
    let state=p.start.slice();
    const history=[];
    for(const [i,cmd] of commands.entries()) {
      const tx=advance(p,state,i+1,cmd);
      if(tx.code) return {error:tx,beat:i+1,state,history};
      history.push({beat:i+1,cmd:[...cmd],state:tx.state,...explain(p,state,tx.state,i+1,cmd)});
      state=tx.state;
    }
    const win=wins(p,state);
    let phase='rehearsing';
    if(win) phase='won';
    else if(commands.length===p.limit) phase='missed';
    else if(!commands.length) phase='blank';
    return {state,history,win,phase};
  }
  function search(p,start=p.start, elapsed=0) {
    if(wins(p,start)) return {path:[],count:1,layers:[]};
    let frontier=new Map([[start.join(), {state:start, ways:1, path:[]}]]);
    const layers=[];
    for(let beat=elapsed+1;beat<=p.limit;beat++) {
      const next=new Map();
      for(const node of frontier.values()){
        for(const a of actions(node.state,0)) for(const b of actions(node.state,1)){
          const cmd=[a,b], tx=advance(p,node.state,beat,cmd);
          if(tx.code) continue;
          const key=tx.state.join();
          if(next.has(key)) next.get(key).ways+=node.ways;
          else next.set(key,{state:tx.state,ways:node.ways,path:[...node.path,cmd]});
        }
      }
      const goal=next.get(p.end.join());
      layers.push({beat,states:next.size,wins:goal?.ways||0});
      if(goal) return {path:goal.path,count:goal.ways,layers};
      frontier=next;
    }
    return {path:null,count:0,layers};
  }
  const api={stations,track,crews,faces,plots,mark,actions,advance,wins,explain,replay,search};
  if(typeof module!=='undefined' && module.exports) module.exports=api;
  else root.Stage=api;
})(globalThis);
