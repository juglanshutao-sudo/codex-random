const Post = ((book) => {
  const start=34, close=74;
  function clock(t){const m=(23*60+t)%1440;return String(Math.floor(m/60)).padStart(2,"0")+":"+String(m%60).padStart(2,"0");}
  function fresh(){return {time:start,place:"post",mail:["open","open","open"],done:false,log:[]};}
  function options(s) {
    if(s.done)return [];
    const out=[],current=book.letters.findIndex(l=>l.id===s.place);
    if(current>=0 && s.mail[current]==="open") {
      const l=book.letters[current];
      for (const [mode,n] of [["fast",2],["slow",5]]){
        if(s.time+n<=l.due)out.push({id:"give-"+mode,type:"give",mode,i:current,label:l[mode],sub:"交给"+l.recipient,at:s.time+n});
      }
    }
    for (const r of book.routes.filter(r=>r.from===s.place)){
      const depart=r.depart.find(t=>t>=s.time);
      if(depart!==undefined && depart+r.ride<=close)out.push({id:"ride-"+r.id,type:"ride",label:"搭"+r.label+"去"+book.places[r.to].name,sub:clock(depart)+" 发车 · 行程 "+r.ride+" 分",to:r.to,depart,at:depart+r.ride});
    }
    for(const [to,n] of Object.entries(book.walks[s.place])){
      if(s.time+n<=close)out.push({id:"walk-"+to,type:"walk",label:"步行至"+book.places[to].name,sub:"沿海堤小路 · 步行 "+n+" 分",to,at:s.time+n});
    }
    if(s.time<close)out.push({id:"wait",type:"wait",label:"原地等一分钟",sub:"时钟前进一分",at:s.time+1});
    out.push({id:"seal",type:"seal",label:"结束今夜邮班",sub:"结算余下的邮袋",at:s.time});
    return out;
  }
  function act(s,id) {
    const a=options(s).find(o=>o.id===id);
    if(!a)throw Error("该行动在当前班次不可用："+id);
    const next={...s,time:a.at,place:a.to||s.place,mail:[...s.mail],log:[...s.log]};
    if(a.type==="give")next.mail[a.i]=a.mode;
    book.letters.forEach((l,i)=>{if(next.mail[i]==="open" && (a.at>l.due||a.type==="seal"||a.at===close))next.mail[i]="missed";});
    next.done=next.mail.every(x=>x!=="open");
    next.log.push(id);
    return next;
  }
  function replay(log) {
    if(!Array.isArray(log)||log.length>close-start+1)throw Error("无效的邮班记录");
    return log.reduce((s,id)=>act(s,id),fresh());
  }
  function archive(s){return JSON.stringify({format:"last-post/1",log:s.log});}
  function restore(raw){const v=JSON.parse(raw);if(v?.format!=="last-post/1")throw Error("邮班档案版本不符");return replay(v.log);}
  function ending(s){const mask=s.mail.reduce((n,v,i)=>n+((v==="fast"||v==="slow")?1<<i:0),0);return {mask,title:book.endings[mask][0],text:book.endings[mask][1]};}
  // FIFO timetables allow a minimum arrival label per place: arriving earlier can always wait.
  function earliest(place,time) {
    const best=Object.fromEntries(Object.keys(book.places).map(k=>[k,Infinity])),settled=new Set();
    best[place]=time;
    for(;;){
      const here=Object.keys(best).filter(k=>!settled.has(k)).sort((a,b)=>best[a]-best[b])[0];
      if(!here||best[here]===Infinity)break;
      settled.add(here);
      for(const [to,n] of Object.entries(book.walks[here]))best[to]=Math.min(best[to],best[here]+n);
      for(const r of book.routes.filter(r=>r.from===here)){
        const departure=r.depart.find(t=>t>=best[here]);
        if(departure!==undefined)best[r.to]=Math.min(best[r.to],departure+r.ride);
      }
    }
    return best;
  }
  function forecast(s,a) {
    if(!["give","ride","walk","wait"].includes(a.type))return [];
    const base=earliest(s.place,s.time),next=earliest(a.to||s.place,a.at),notes=[];
    for(const [i,l] of book.letters.entries()){
      if(s.mail[i]!=="open"||a.i===i)continue;
      if(base[l.id]+2<=l.due && next[l.id]+2>l.due)notes.push("将错过"+book.places[l.id].name+"签收");
    }
    if(a.type==="give"){
      const leave=book.routes.filter(r=>r.from===s.place).flatMap(r=>r.depart.filter(t=>t>=s.time&&t<a.at).map(t=>({r,t}))).sort((x,y)=>x.t-y.t)[0];
      if(leave)notes.push("赶不上 "+clock(leave.t)+" "+leave.r.label);
    }
    return notes;
  }
  function receipt(before,a,after){
    if(a.type==="give")return book.letters[a.i][a.mode+"Text"];
    if(a.type==="seal")return "你扣上皮袋的铜搭扣。还没寄到的信，将和这班夜邮一起归档。";
    if(a.type==="wait")return "分针跳过一道黑线。你听到近处的水声。";
    if(a.type==="walk")return "你沿着盐粒结白的海堤走了 "+(a.at-before.time)+" 分钟，在"+book.places[after.place].name+"放下邮袋，松了松肩带。";
    return clock(a.depart)+"，你登上"+a.label.slice(1,a.label.indexOf("去"))+"。"+book.rideText[a.id.slice(5)]+clock(a.at)+" 抵达"+book.places[after.place].name+"。";
  }
  return {start,close,clock,fresh,options,act,replay,archive,restore,ending,earliest,forecast,receipt,book};
})(typeof module!=="undefined" ? require("./story.js") : Story);
if(typeof module!=="undefined")module.exports=Post;
