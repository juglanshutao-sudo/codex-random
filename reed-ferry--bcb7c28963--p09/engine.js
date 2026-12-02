/* The same deterministic rules run in a browser, the solver, and the log verifier. */
const Reed = (() => {
  const banks = ["苇西", "柳东"];
  const tides = ["初涨", "上潮", "满潮", "初落", "下潮", "低潮"];
  const depth = [4, 6, 8, 7, 5, 3];
  const names = ["晓渡", "赶集", "晚汛"];
  const passenger = (name, bank, weight, ready, due, item) => ({name, bank, weight, ready, due, item});
  const days = [
    {title:names[0], offset:0, hour:6, note:"晨雾初散。把赶早的人送过河。", people:[
      passenger("阿禾",0,2,0,3,"两篮青菜"), passenger("陶师傅",0,4,0,6,"一匣新碗"),
      passenger("柳婶",1,3,0,4,"半篓鸭蛋"), passenger("小满",1,1,1,6,"一封家书")]},
    {title:names[1], offset:3, hour:9, note:"圩场开市，两岸的担子都重了。", people:[
      passenger("茶娘",0,3,0,3,"春茶"),passenger("篾匠",0,3,0,5,"竹筛"),
      passenger("沈伯",1,4,0,6,"石磨"),passenger("银杏",1,1,1,5,"绣样"),
      passenger("药郎",0,2,3,8,"药箱"),passenger("青嫂",1,2,4,9,"酱坛")]},
    {title:names[2], offset:4, hour:15, note:"收汛之前，最后一拨人还在路上。", people:[
      passenger("莲子",0,2,0,7,"灯芯"),passenger("陈叔",0,4,0,7,"棉被"),
      passenger("孟婆婆",1,4,0,10,"面饼"),passenger("桥生",1,3,2,8,"秧盘"),
      passenger("冬青",0,5,2,8,"靛缸"),passenger("杏姑",0,5,5,11,"药酒"),
      passenger("周师",1,4,2,6,"木匣"),passenger("福庆",0,5,7,14,"夜灯")]}
  ];
  const start = () => ({t:0, bank:0, mask:0});
  const phase = (d,t) => (d.offset+t)%depth.length;
  const water = (d,t) => depth[phase(d,t)];
  const done = (s,i) => Boolean(s.mask & (1<<i));
  const weight = (d,ids) => ids.reduce((n,i)=>n+d.people[i].weight,0);
  const eligible = (d,s,i) => !done(s,i) && d.people[i].ready<=s.t && d.people[i].bank===s.bank;
  function status(d,s) {
    if (s.mask === (1<<d.people.length)-1) return "won";
    if (d.people.some((p,i)=>!done(s,i) && s.t>=p.due)) return "lost";
    return "playing";
  }
  function reason(d,s,a) {
    if (status(d,s)!=="playing") return "本班已结算";
    if (!a || typeof a!=="object") return "动作格式错误";
    if (a.type==="wait") return Object.keys(a).length===1 ? "" : "等潮记录多出字段";
    if (a.type!=="cross" || !Array.isArray(a.ids) || Object.keys(a).length!==2) return "渡运记录格式错误";
    const ids=a.ids;
    if (ids.length>2) return "船上只有两个客位";
    if (ids.some((i,k)=>!Number.isInteger(i)|| i<0 || i>=d.people.length || ids.indexOf(i)!==k)) return "客票编号错误或重复";
    if (ids.some(i=>!eligible(d,s,i))) return "这位客人不在本岸候渡";
    if (1+weight(d,ids)>water(d,s.t)) return "吃水超过本刻水深";
    return "";
  }
  function step(d,s,a) {
    const error=reason(d,s,a);
    if(error) throw Error(error);
    if(a.type==="wait") return {...s,t:s.t+1};
    const mask=a.ids.reduce((m,i)=>m | (1<<i),s.mask);
    return {t:s.t+1,bank:1-s.bank,mask};
  }
  function moves(d,s) {
    if(status(d,s)!=="playing") return [];
    const ids=d.people.map((_,i)=>i).filter(i=>eligible(d,s,i));
    const sets=[];
    for (const i of ids) {
      sets.push([i]);
      for(const j of ids) if(j>i) sets.push([i,j]);
    }
    return [...sets.reverse().map(ids=>({type:"cross",ids})),{type:"wait"},{type:"cross",ids:[]}].filter(a=>!reason(d,s,a));
  }
  function solve(d,initial=start()) {
    const queue=[{s:initial,path:[]}], seen=new Set();
    for(let k=0;k<queue.length;k++){
      const {s,path}=queue[k], key=[s.t,s.bank,s.mask].join("-");
      if(seen.has(key)) continue;
      seen.add(key);
      if(status(d,s)==="won") return path;
      for(const a of moves(d,s)) queue.push({s:step(d,s,a),path:[...path,a]});
    }
    return null;
  }
  function replay(day,actions) {
    if(!Number.isInteger(day) || !days[day] || !Array.isArray(actions) || actions.length>25) throw Error("班次或日志长度错误");
    const d=days[day]; let s=start();
    for(let i=0;i<actions.length;i++){
      try {s=step(d,s,actions[i]);} catch(e){throw Error("第 "+(i+1)+" 步："+e.message);}
    }
    return s;
  }
  function records(day,actions) {
    const d=days[day]; let s=start();
    return actions.map(a=>{
      const next=step(d,s,a), waiting=a.type==="wait", ids=waiting?[]:a.ids;
      const r={tick:s.t,from:banks[s.bank],to:banks[next.bank],phase:tides[phase(d,s.t)],water:water(d,s.t),draft:waiting?null:1+weight(d,ids),passengers:ids.map(i=>d.people[i].name),action:waiting?"等潮":"渡河"};
      s=next; return r;
    });
  }
  function report(day,actions){
    const s=replay(day,actions);
    return {format:"reed-ferry/1",day,actions,records:records(day,actions),result:{...s,status:status(days[day],s)}};
  }
  function verify(r){
    if(!r || r.format!=="reed-ferry/1") throw Error("不支持的航簿格式");
    const expected=report(r.day,r.actions);
    // Compare structured data independently of JSON object key order.
    function equal(a,b){
      if(a===b) return true;
      if(!a||!b||typeof a!=="object"||typeof b!=="object"||Array.isArray(a)!==Array.isArray(b)) return false;
      const keys=Object.keys(a);
      return keys.length===Object.keys(b).length&&keys.every(k=>Object.hasOwn(b,k)&&equal(a[k],b[k]));
    }
    if(!equal(r,expected)) throw Error("逐刻记录或结算与重演不符");
    return expected;
  }
  return {days,banks,tides,depth,start,phase,water,done,weight,eligible,status,reason,step,moves,solve,replay,records,report,verify};
})();
if(typeof module!=="undefined" && module.exports) module.exports=Reed;
