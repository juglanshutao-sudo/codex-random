"use strict";

function createConsole(E) {
  const fmt = x => x === null || x === undefined ? "·" : String(x);
  const sign = x => x === null ? "·" : (x>0 ? "+" : "") + x;
  const labels = {queued:"候读",seeking:"寻位",reading:"读取",done:"交付"};
  const help = [
    "输入数字执行屏幕列出的选择，或输入 mount D1 A / read D1 J1 / unload D1 / wait。",
    "step fifo|batch  由该策略决定一步     auto fifo|batch  代班至首次逾期或结班",
    "finish fifo|batch  直接结班           points  列出首次逾期前的调度点",
    "rewind 序号 fifo|batch  返回该点亲自改判，策略补全原班次供结班时核对",
    "chart  查看设备时间图    score  逐件成绩    events  已发生事件    compare  两线对照",
    "log  决策日志    status  当班状态    help  此帮助"
  ].join("\n");
  function board(s, available) {
    const v=E.view(s), lines=["t="+v.t+"  "+(v.done?"交班":"值班")+"   "+s.scene.name];
    lines.push("臂  "+(v.arm?v.arm.op+" "+v.arm.tape+" → "+v.arm.drive+"，至 "+v.arm.end:"空闲"));
    for(const d of v.drives) lines.push(d.id+"  "+(d.tape||"空槽")+"  磁头="+d.head+
      "  "+d.phase+(d.job?" "+d.job:"")+(d.until!==null?"，至 "+d.until:""));
    const current=v.jobs.filter(j=>j.status!=="done");
    lines.push("已到未交付  "+(current.length?current.map(j=>j.id+"@"+j.tape+"["+j.pos+","+
      (j.pos+j.size)+") 到"+j.at+" 限"+j.due+" "+labels[j.status]+(j.late!==null?" ⚑":"")).join(" | "):"无"));
    const choices=available || E.choices(v);
    if(choices.length) lines.push(...choices.map((c,i)=>"  "+(i+1)+". "+c));
    if(v.done) lines.push("输入 score 或 chart 查看本班结果。");
    return lines.join("\n");
  }
  function score(s) {
    const m=E.stats(s);
    return ["t="+m.clock+"  挂卷="+m.mounts+" 卸卷="+m.unloads+" 最长首读等待="+m.longest+" 逾期件="+m.missed,
      "请求  到达  截止  首读  完成  首次逾期  等待  迟交量",
      ...m.jobs.map(j=>[j.id,j.at,j.due,j.first,j.end,j.miss,j.wait,j.tardy].map(fmt).join("  "))].join("\n");
  }
  function chart(s, from=0) {
    const rows=["资源时间图 ["+from+", "+s.t+")，区间右端不占用设备"];
    for(const res of ["ARM","D1","D2"]) {
      const entries=s.spans.filter(x=>x.resource===res && x.end>from && x.start<s.t);
      let at=from;
      const lanes=[];
      for(const x of entries) {
        const begin=Math.max(from,x.start), end=Math.min(s.t,x.end);
        if(begin>at) lanes.push("["+at+","+begin+") idle");
        lanes.push("["+begin+","+end+") "+x.op+" "+x.item);
        at=end;
      }
      if(at<s.t) lanes.push("["+at+","+s.t+") idle");
      rows.push(res+"  "+(lanes.join(" | ")||"·"));
    }
    return rows.join("\n");
  }
  function comparison(a,b) {
    const c=E.compare(a,b);
    if(!c.before && !c.after) return "两条决策日志相同。";
    const brief = x => x ? "t="+x.t+" "+x.command : "结束";
    const cut=(c.before||c.after).t;
    const metric=s=>{const m=E.stats(s);return "交班 "+m.clock+"，挂/卸 "+m.mounts+"/"+m.unloads+
      "，最长等待 "+m.longest+"，逾期 "+m.missed;};
    const lines=["分歧 #"+c.index+"  原 "+brief(c.before)+" → 改 "+brief(c.after),
      "原班 "+metric(a),"改班 "+metric(b),
      "请求  首读(原→改) 完成(原→改) 逾期刻(原→改) 等待差 完成差"];
    for(const j of c.jobs) {
      const x=j.before,y=j.after;
      const field=k=>fmt(x[k])+"→"+fmt(y&&y[k]);
      lines.push([j.id,field("first"),field("end"),field("miss"),sign(j.waitDelta),sign(j.endDelta)].join("  "));
    }
    lines.push("原班 "+chart(a,cut),"改班 "+chart(b,cut));
    return lines.join("\n");
  }
  function restore(record) {
    if(record.version===1) return {s:E.replay(record),original:null,lastFork:null};
    if(record.version!==2 || !Object.hasOwn(record,"branch")) throw new Error("无法识别值班存档版本或分支信息。");
    const line=actions=>({version:1,scene:record.scene,actions});
    const s=E.replay(line(record.actions)), b=record.branch;
    if(b===null) return {s,original:null,lastFork:null};
    if(!b || !Number.isSafeInteger(b.index) || b.index<0 || !Array.isArray(b.originalActions))
      throw new Error("分支记录格式无效。");
    const original=E.replay(line(b.originalActions));
    if(!E.view(original).done) throw new Error("原班次记录未交班。");
    const point=E.checkpoints(E.save(original)).find(p=>p.index===b.index);
    if(!point || point.t!==b.t || point.original!==b.original || s.log.length<b.index)
      throw new Error("无法核实原班次的调度点。");
    const diff=E.compare(original,s);
    if(diff.index!==b.index) throw new Error("两线首个分歧与存档不符。");
    const pending=s.log.length===b.index;
    if(pending ? b.changed!==null :
        (b.changed!==diff.after.command || diff.after.t!==b.t || !point.choices.includes(b.changed)))
      throw new Error("改判动作与日志不符。");
    return {s,original,lastFork:pending?{index:b.index,original:b.original}:null};
  }
  function session(scene, record=null) {
    const x=record ? restore(record) : {s:E.start(scene),original:null,lastFork:null};
    function options() {
      return E.choices(E.view(x.s)).filter(cmd=>!x.lastFork || cmd!==x.lastFork.original);
    }
    function status() {
      const pending=x.lastFork?"等待改判 #"+x.lastFork.index+"，原决定 "+x.lastFork.original+"。\n":"";
      return pending+board(x.s,options());
    }
    function save() {
      const base=E.save(x.s);
      let branch=null;
      if(x.original) {
        const diff=E.compare(x.original,x.s);
        branch={index:diff.index,t:diff.before.t,original:diff.before.command,
          changed:diff.after?diff.after.command:null,originalActions:E.save(x.original).actions};
      }
      return {version:2,scene:base.scene,actions:base.actions,branch};
    }
    function dispatch(input) {
      input=String(input).trim();
      const words=input.split(/\s+/), verb=words[0];
      if(!input || verb==="status") return status();
      if(verb==="help") return help;
      if(verb==="score") return score(x.s);
      if(verb==="chart") return chart(x.s);
      if(verb==="events") return x.s.events.map(e=>e.t+" "+e.kind+" "+e.detail).join("\n")||"无事件";
      if(verb==="log") return x.s.log.map((a,i)=>"#"+i+" "+a.t+" "+a.command).join("\n")||"尚未派工";
      if(verb==="points") return E.checkpoints(E.save(x.s)).map(p=>
        "#"+p.index+" t="+p.t+" "+p.original+"  可改 "+p.choices.join(" / ")).join("\n")||"尚无可替换的决策";
      if(verb==="compare") {
        if(!x.original) throw new Error("先以 rewind 建立原班次。");
        if(!E.view(x.s).done) throw new Error("改班交班后可查看两线对照。");
        return comparison(x.original,x.s);
      }
      if(verb==="rewind") {
        if(words.length!==3 || !/^\d+$/.test(words[1]) || !["fifo","batch"].includes(words[2]))
          throw new Error("用法：rewind 序号 fifo|batch");
        const index=Number(words[1]), r=E.save(x.s);
        const point=E.checkpoints(r).find(p=>p.index===index);
        if(!point) throw new Error("请选择 points 中列出的序号。");
        const old=E.run(E.replay(r),words[2]), restored=E.replay(r,index);
        x.original=old; x.s=restored; x.lastFork={index,original:point.original};
        return status();
      }
      const missedBefore=x.s.jobs.some(j=>j.late!==null);
      if(["auto","finish","step"].includes(verb)) {
        const mode=words[1];
        if(words.length!==2 || !["fifo","batch"].includes(mode)) throw new Error("策略选 fifo 或 batch。");
        if(x.lastFork) throw new Error("回到调度点后，先亲自改一条决定。");
        if(E.view(x.s).done) throw new Error("已交班，可查看成绩或返回调度点。");
        let n=0;
        while(!E.view(x.s).done) {
          if(n++>=20000) throw new Error("Policy exceeded 20000 actions");
          E.apply(x.s,E.policy(E.view(x.s),mode));
          if(verb==="step" || (verb==="auto" && !missedBefore && x.s.jobs.some(j=>j.late!==null))) break;
        }
      } else {
        const opts=options();
        const cmd=/^\d+$/.test(input)?opts[Number(input)-1]:words.join(" ");
        if(!cmd) throw new Error("该选项不存在。");
        if(x.lastFork && cmd===x.lastFork.original) throw new Error("请选择不同于原班次的决定。");
        E.apply(x.s,cmd);
        x.lastFork=null;
      }
      const late=x.s.jobs.filter(j=>j.late!==null);
      const banner=!missedBefore && late.length?"首次逾期 t="+Math.min(...late.map(j=>j.late))+
        "。可用 points / rewind 改判。\n":"";
      return banner+status();
    }
    return {state:x,dispatch,save,options};
  }
  return {board,score,chart,comparison,session,help};
}
if (typeof module !== "undefined" && module.exports) module.exports = createConsole(require("./engine.js"));
