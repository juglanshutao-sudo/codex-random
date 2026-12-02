/* Rules shared by the local browser entry and the replay verifier. */
(function (root) {
  "use strict";
  const recipes = [
    {name:"盐卷", heat:180, turns:2, kind:"roll"},
    {name:"芝麻圆包", heat:180, turns:3, kind:"round"},
    {name:"乡村麦包", heat:200, turns:3, kind:"round"},
    {name:"迷你法棍", heat:220, turns:2, kind:"wand"},
    {name:"黑麦脊", heat:200, turns:2, kind:"wand"},
    {name:"黄油辫", heat:180, turns:3, kind:"roll"},
  ];
  const shifts = [
    {name:"清晨第一炉", start:360, length:12, heat:180, orders:[[0,0,2],[1,0,3],[2,3,7],[3,6,10]]},
    {name:"赶集的早班", start:440, length:15, heat:200, orders:[[4,0,1],[3,2,5],[2,0,4],[1,7,10],[5,8,12]]},
    {name:"最后一筐", start:930, length:17, heat:220, orders:[[3,0,2],[0,4,7],[2,1,4],[4,7,10],[5,5,8],[3,11,14]]},
  ];
  const settings = [180,200,220];
  function start(id=0) {
    const sh=shifts[id];
    if (!sh) throw Error("未知班次");
    return {id,t:0,heat:sh.heat,target:sh.heat,jobs:sh.orders.map(()=>({state:"rack",left:0}))};
  }
  function score(s) { return s.jobs.filter(j=>j.state==="sold").length; }
  function ended(s) {
    return s.t>=shifts[s.id].length || s.jobs.every(j=>j.state==="sold" || j.state==="lost");
  }
  function reason(s,i) {
    const sh=shifts[s.id], [r,early,late]=sh.orders[i], j=s.jobs[i];
    if(j.state==="sold") return "已交付";
    if(j.state==="lost") return "已错过";
    if(j.state==="oven") return "炉中 · 余 "+j.left+" 轮";
    if(s.t<early) return "还需 "+(early-s.t)+" 轮发酵";
    if(s.t>late) return "已过发";
    if(s.heat!==recipes[r].heat) return "需 "+recipes[r].heat+"° 炉温";
    if(s.jobs.filter(k=>k.state==="oven").length>=2) return "两个炉位已满";
    return "";
  }
  function legal(s) {
    if(ended(s)) return [];
    const a=["wait",...settings.filter(h=>h!==s.target).map(h=>"heat:"+h)];
    s.jobs.forEach((_,i)=>{if(!reason(s,i)) a.push("load:"+i);});
    return a;
  }
  function step(state,act) {
    if(!legal(state).includes(act)) throw Error("当前无法执行 "+act);
    const s={...state,jobs:state.jobs.map(j=>({...j}))}, sh=shifts[s.id];
    if(act.startsWith("heat:")) s.target=Number(act.slice(5));
    if(act.startsWith("load:")){
      const i=Number(act.slice(5)), r=recipes[sh.orders[i][0]];
      const slot=s.jobs.some(j=>j.state==="oven" && j.slot===0)?1:0;
      s.jobs[i]={state:"oven",left:r.turns,slot};
    }
    // Bake at the temperature shown at turn start. Heat changes at turn end.
    s.jobs.forEach((j,i)=>{
      if(j.state==="oven" && Math.abs(s.heat-recipes[sh.orders[i][0]].heat)<=10){
        j.left--;
        if(!j.left) {j.state="sold"; delete j.slot;}
      }
    });
    s.heat+=Math.sign(s.target-s.heat)*10;
    s.t++;
    s.jobs.forEach((j,i)=>{
      if(j.state==="rack" && s.t>sh.orders[i][2]) j.state="lost";
      if(s.t>=sh.length && j.state!=="sold") {j.state="lost"; j.left=0; delete j.slot;}
    });
    return s;
  }
  function replay(id,actions) {
    if(!Number.isInteger(id) || !shifts[id] || !Array.isArray(actions) || actions.length>shifts[id].length) throw Error("班次记录格式有误");
    return actions.reduce((s,a,i)=>{
      if(!legal(s).includes(a)) throw Error("第 "+(i+1)+" 轮动作不可执行");
      return step(s,a);
    },start(id));
  }
  function validateRecording(record){
    if(!record || typeof record!=="object" || Array.isArray(record)) throw Error("无效的班记文件");
    const versioned="format" in record || "version" in record;
    if(versioned && (record.format!=="oven-tide" || record.version!==1)) throw Error("未知班记格式或版本");
    return replay(record.id,record.actions);
  }
  const api={recipes,shifts,settings,start,score,ended,reason,legal,step,replay,validateRecording};
  if(typeof module==="object" && module.exports) module.exports=api;
  else root.Oven=api;
})(globalThis);
