/* Support Score — exact score time on a 1/48 beat grid, doubled for transitions. */
(function (root) {
  "use strict";
  const UNIT = 96;
  const lanes = ["LG", "LS", "RS", "RG"];
  const vectors = {F:[0,1], FR:[1,1], R:[1,0], BR:[1,-1], B:[0,-1], BL:[-1,-1], L:[-1,0], FL:[-1,1], C:[0,0]};
  const dirs = {F:"向前",FR:"右前",R:"向右",BR:"右后",B:"向后",BL:"左后",L:"向左",FL:"左前",C:"收脚"};
  const feet = {L:"左",R:"右"};
  const laneNames = {LG:"左腿姿态",LS:"左脚承重",RS:"右脚承重",RG:"右腿姿态"};
  const other = f => f === "L" ? "R" : "L";
  const gcd = (a,b) => b ? gcd(b,a%b) : a;
  function ticks(value) {
    const m = /^(\d{1,5})(?:\/(\d{1,4})|\.(\d{1,4}))?$/.exec(String(value).trim());
    if (!m) throw Error("请用非负整数、小数或分数填写拍位。");
    const d = m[3] ? 10 ** m[3].length : Number(m[2] || 1);
    const n = Number(m[1]) * (m[3] ? d : 1) + Number(m[3] || 0);
    if (!d || (48*n) % d) throw Error("拍位须落在 1/48 拍网格上，例如 1/3、1/2 或 3/4。");
    return UNIT*n/d;
  }
  function frac(t) {
    const g = gcd(t,UNIT);
    return UNIT/g === 1 ? String(t/g) : (t/g)+"/"+(UNIT/g);
  }
  function practiceRange(score) {
    if(score.rehearsal===undefined) return null;
    const range=score.rehearsal;
    if(!range || ![range.from,range.to].every(v=>typeof v==="string" || typeof v==="number"))
      throw Error("拍位 A 和 B 需要填写整数或分数。");
    const a=ticks(range.from), b=ticks(range.to);
    if(b<=a || b>score.meter*score.bars*UNIT)
      throw Error("片段终点须在起点之后，且落在全谱范围内。");
    return {a,b};
  }
  function practiceRows(compiled,{a,b}) {
    const inside=compiled.rows.filter(r=>r.t>a && r.t<b);
    return [{...compiled.at(a),t:a},...inside,{...compiled.at(b),t:b}];
  }
  function validate(s) {
    if (!s || s.format !== "support-score/1") throw Error("需要 support-score/1 格式的舞谱文件。");
    if (typeof s.title !== "string" || !s.title.trim() || s.title.length > 72) throw Error("标题应为 1 至 72 字。");
    if (s.instructions !== undefined && (typeof s.instructions !== "string" || s.instructions.length>500)) throw Error("跟练说明须为 500 字以内的文本。");
    if (!Number.isInteger(s.bars) || s.bars < 1 || s.bars > 8 || ![2,3,4,6].includes(s.meter)) throw Error("支持 1–8 小节和每小节 2、3、4、6 拍。");
    if (!["L","R","both","?"].includes(s.initial) || !Number.isInteger(s.bpm) || s.bpm < 30 || s.bpm > 200 || !Number.isFinite(s.stride) || s.stride < 0.4 || s.stride > 1.6) throw Error("检查起始承重、速度（30–200）与示意步幅（0.4–1.6）。");
    if (!Array.isArray(s.events) || s.events.length>256) throw Error("单份舞谱最多 256 个符号。");
    practiceRange(s);
    const seen = new Set();
    return s.events.map(e => {
      if (!e || typeof e.id !== "string" || !/^[a-zA-Z0-9_-]{1,36}$/.test(e.id) || seen.has(e.id)) throw Error("符号编号缺失、重复或格式错误。");
      seen.add(e.id);
      if (!lanes.includes(e.lane) || typeof e.dir!=="string" || !Object.hasOwn(vectors,e.dir) || !["move","hold"].includes(e.kind) || (e.kind==="hold" && e.lane[1]!=="S")) throw Error("符号 "+e.id+" 的谱栏或动作不受支持。");
      if (![e.at,e.dur].every(v=>typeof v==="string" || typeof v==="number")) throw Error("符号 "+e.id+" 的拍位须为数字或分数字符串。");
      const a=ticks(e.at), len=ticks(e.dur);
      if (len <= 0 || a+len > s.bars*s.meter*UNIT) throw Error("符号 "+e.id+" 的区间超出谱页，或时长为零。");
      return {...e, a, b:a+len, mid:a+len/2, f:e.lane[0]};
    }).sort((a,b)=>a.a-b.a || a.id.localeCompare(b.id));
  }
  function target(position,f,dir,stride) {
    const base = position[other(f)], [dx,dy]=vectors[dir];
    const norm=Math.hypot(dx,dy) || 1;
    return [base[0]+(f==="L"?-.16:.16)+stride*dx/norm, base[1]+stride*dy/norm];
  }
  function compile(score) {
    const events=validate(score), end=score.bars*score.meter*UNIT;
    const issues=[], issueKeys=new Set();
    function flag(ids,t,msg) {
      const key=ids.slice().sort().join(" ")+msg;
      if (!issueKeys.has(key)) {issueKeys.add(key);issues.push({ids,t,msg});}
    }
    for(let i=0;i<events.length;i++) {
      const e=events[i];
      for(const p of events.slice(i+1)) {
        if(p.a>=e.b) break;
        const sameFoot=e.f===p.f;
        if(sameFoot || (e.lane[1]==="S" && p.lane[1]==="S" && e.kind==="move" && p.kind==="move"))
          flag([e.id,p.id],p.a,sameFoot?"同脚有重叠指令":"两脚同时换重，支撑次序未指定");
        else if (e.lane[1]==="S" && p.lane[1]==="S" && e.kind!==p.kind) {
          const hold=e.kind==="hold"?e:p, step=e.kind==="move"?e:p;
          if(hold.a>step.a || hold.b<step.b) flag([e.id,p.id],p.a,"并脚均分时，持重须覆盖完整落步");
        }
      }
    }
    let weight=score.initial;
    // Ground contact has its own history. A gesture can specify it even when support is unknown.
    const planted={L:weight==="?"?"?":weight==="L"||weight==="both",
                   R:weight==="?"?"?":weight==="R"||weight==="both"};
    let pos={L:[-.08,0],R:[.08,0]}, lastSupport=[];
    const steps=events.filter(e=>e.lane[1]==="S" && e.kind==="move");
    const marks=[...new Set([0,end,...events.flatMap(e=>e.lane[1]==="S" && e.kind==="move"?[e.a,e.mid,e.b]:[e.a,e.b])])].sort((a,b)=>a-b);
    const snapshots=[], placements=[];
    for(const t of marks) {
      let finish="";
      for(const e of steps.filter(e=>e.b===t && !e.blocked)) {
        const opposite=other(e.f), previousContact=planted[opposite];
        weight=e.keep?"both":e.f;
        planted[e.f]=true;
        planted[opposite]=Boolean(e.keep);
        finish=e.keep?"并脚均分":previousContact===true?feet[opposite]+"脚释放":feet[e.f]+"脚落稳";
        lastSupport=e.keep?[e.id,e.keep.id]:[e.id];
      }
      const active=events.filter(e=>e.a<=t && t<e.b);
      const holds=active.filter(e=>e.kind==="hold");
      for(const hold of holds) {
        if(weight==="?" && planted[hold.f]!==false) planted[hold.f]=true;
      }
      for(const e of steps.filter(e=>e.a===t)) {
        const opposite=other(e.f);
        e.keep=events.find(h=>h.kind==="hold" && h.f===opposite && h.a<=e.a && h.b>=e.b);
        e.from=(weight==="both" || (weight==="?" && e.keep))?opposite:weight;
        e.blocked=weight===e.f || planted[opposite]===false;
        if(e.blocked) {
          flag([...new Set([e.id,...lastSupport])],t,feet[e.f]+"脚起步缺少对侧承托。先由"+feet[opposite]+"脚接重；停在原处可改为持重。");
          continue;
        }
        pos={...pos,[e.f]:target(pos,e.f,e.dir,score.stride)};
        planted[e.f]=true;
        placements.push({t, f:e.f, id:e.id, p:pos[e.f]});
      }
      const step=active.find(e=>e.lane[1]==="S" && e.kind==="move");
      let support=weight, phase=weight==="?"?"支撑未指定":"保持";
      if(step?.blocked) phase="起步需先换重";
      else if(step) {
        if(t<step.mid) {phase=feet[step.f]+"脚触地";support=step.from;}
        else {phase=feet[step.f]+"脚承接";support=step.from==="?"?"?":"transfer";}
      } else if(holds.length) phase=holds.map(h=>feet[h.f]+"脚持重").join("、");
      else if(finish) phase=finish;
      const air={};
      for(const e of active) {
        if(e.lane[1]==="G") {
          if(planted[e.f]===true || (step && !step.blocked)) {
            flag([...new Set([e.id,...(step?[step.id]:lastSupport)])],t,"承重或接触中的"+feet[e.f]+"脚同时作自由腿姿态");
          } else {
            air[e.f]={p:target(pos,e.f,e.dir,score.stride),dir:e.dir};
            planted[e.f]=false;
            if(!step && !holds.length) phase=feet[e.f]+"腿姿态";
          }
        }
        if(e.kind==="hold" && (planted[e.f]===false || (weight!=="?" && weight!=="both" && weight!==e.f)))
          flag([...new Set([e.id,...lastSupport])],t,feet[e.f]+"脚持重之前尚未承重");
      }
      if(planted.L===false && planted.R===false && active.some(e=>e.lane[1]==="G"))
        flag(active.filter(e=>e.lane[1]==="G").map(e=>e.id),t,"两脚同时离地，超出水平面支撑模型");
      const contact={...planted};
      snapshots.push({t,support,phase,contact,air,pos,active:active.map(e=>e.id)});
    }
    const at=t => {
      const p=snapshots.findLast(s=>s.t<=Math.min(end,Math.max(0,t)));
      // A release at a boundary is instantaneous. Subsequent empty time is a hold.
      return t>p.t && (p.phase.endsWith("释放") || p.phase.endsWith("落稳") || p.phase==="并脚均分") ? {...p,phase:"保持"} : p;
    };
    const rows=[...new Set([...marks,...Array.from({length:end/48+1},(_,i)=>48*i)])].sort((a,b)=>a-b).map(t=>({...at(t),t}));
    return {end,events,issues,steps,placements,at,rows};
  }
  function mirror(score) {
    const reflect={FR:"FL",FL:"FR",R:"L",L:"R",BR:"BL",BL:"BR"};
    return {...score,initial:["L","R"].includes(score.initial)?other(score.initial):score.initial,events:score.events.map(e=>({...e,lane:other(e.lane[0])+e.lane[1],dir:reflect[e.dir] || e.dir}))};
  }
  const api={UNIT,lanes,dirs,feet,laneNames,ticks,frac,validate,compile,mirror,practiceRange,practiceRows};
  root.Score=api;
  if(typeof module!=="undefined") module.exports=api;
})(globalThis);
