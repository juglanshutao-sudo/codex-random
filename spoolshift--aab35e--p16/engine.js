"use strict";

function createSpoolShift() {
  const ids = ["D1", "D2"];
  const number = (x, min = 0) => Number.isSafeInteger(x) && x >= min && x <= 1000000;
  const token = x => typeof x === "string" && /^[A-Za-z][A-Za-z0-9_-]{0,31}$/.test(x);
  function check(ok, message) {
    if (!ok) throw new Error(message);
  }
  function normalize(input) {
    check(input && typeof input === "object", "Scenario must be an object");
    const tapes = input.tapes;
    check(Array.isArray(tapes) && tapes.length >= 3 && tapes.length <= 6 &&
      tapes.every(token) && new Set(tapes).size === tapes.length, "Supply 3–6 unique tape IDs");
    const p = input.params || {};
    for (const key of ["mount", "unload", "seek", "read", "aging"]) {
      check(number(p[key], 1), key + " must be an integer in 1..1000000");
    }
    check(Array.isArray(input.jobs) && input.jobs.length > 0 && input.jobs.length <= 200,
      "Supply 1–200 requests");
    const seen = new Set();
    const jobs = input.jobs.map((j, i) => {
      check(j && token(j.id) && !seen.has(j.id), "Bad or duplicate request ID at row " + (i + 1));
      seen.add(j.id);
      check(tapes.includes(j.tape), "Unknown tape on " + j.id);
      check(number(j.at) && number(j.pos) && number(j.size, 1) && number(j.due) &&
        j.due >= j.at, "Invalid time, position, size or deadline on " + j.id);
      return {id:j.id, tape:j.tape, at:j.at, pos:j.pos, size:j.size, due:j.due, order:i};
    });
    return {name:String(input.name || "Night shift"), tapes:tapes.slice(), params:{
      mount:p.mount, unload:p.unload, seek:p.seek, read:p.read, aging:p.aging}, jobs};
  }

  function start(input) {
    const scene = normalize(input);
    const jobs = scene.jobs.map(j => ({...j, status:"hidden", first:null, end:null, late:null}));
    const drives = ids.map(id => ({id, tape:null, head:0, phase:"idle", until:null, job:null}));
    const s = {scene, jobs, drives, t:0, arm:null, events:[], spans:[], log:[], mounts:0, unloads:0};
    settle(s);
    return s;
  }
  function note(s, kind, detail) { s.events.push({t:s.t, kind, detail}); }
  function span(s, resource, op, item, end) {
    if (end > s.t) s.spans.push({resource, op, item, start:s.t, end});
  }
  function settle(s) {
    const t = s.t;
    if (s.arm && s.arm.end === t) {
      const {drive, tape, op} = s.arm;
      const d = s.drives.find(x => x.id === drive);
      if (op === "unload") d.tape = null;
      d.head = 0;
      d.phase = "idle";
      d.until = null;
      s.arm = null;
      note(s, op + "-end", drive + " " + tape);
    }
    for (const d of s.drives) {
      if (d.until !== t || !d.job) continue;
      const j = s.jobs.find(x => x.id === d.job);
      if (d.phase === "seek") {
        d.head = j.pos;
        d.phase = "read";
        d.until = t + j.size * s.scene.params.read;
        j.first = t;
        j.status = "reading";
        span(s, d.id, "read", j.id, d.until);
        note(s, "first-read", j.id + " on " + d.id);
      } else if (d.phase === "read") {
        d.head = j.pos + j.size;
        d.phase = "idle";
        d.until = null;
        d.job = null;
        j.end = t;
        j.status = "done";
        note(s, "complete", j.id + " on " + d.id);
      }
    }
    for (const j of s.jobs) {
      if (j.at === t && j.status === "hidden") {
        j.status = "queued";
        note(s, "arrival", j.id);
      }
    }
    for (const j of s.jobs) {
      if (j.due + 1 === t && (j.end === null || j.end > j.due) && j.late === null) {
        j.late = t;
        note(s, "deadline-miss", j.id);
      }
    }
  }

  function view(s) {
    const present = s.jobs.filter(j => j.status !== "hidden");
    return {t:s.t, canWait:nextEvent(s)!==null, params:{...s.scene.params}, tapes:s.scene.tapes.slice(),
      drives:s.drives.map(d=>({...d})), arm:s.arm && {...s.arm}, jobs:present.map(j=>{
        const {order, ...visible} = j;
        return visible;
      }), done:s.jobs.every(j=>j.status === "done") && !s.arm};
  }
  function choices(v) {
    if (v.done) return [];
    const ready = v.jobs.filter(j=>j.status === "queued");
    const loaded = new Set(v.drives.map(d=>d.tape));
    const out = [];
    for (const d of v.drives) {
      if (d.phase !== "idle") continue;
      if (d.tape) {
        for (const j of ready.filter(j=>j.tape === d.tape)) out.push("read " + d.id + " " + j.id);
        if (!v.arm) out.push("unload " + d.id);
      } else if (!v.arm) {
        for (const tape of new Set(ready.map(j=>j.tape))) {
          if (!loaded.has(tape)) out.push("mount " + d.id + " " + tape);
        }
      }
    }
    if (v.canWait) out.push("wait");
    return out;
  }
  function nextEvent(s) {
    const times = [];
    for (const j of s.jobs) {
      if (j.status === "hidden") times.push(j.at);
      else if (j.end === null && j.late === null) times.push(j.due + 1);
    }
    for (const d of s.drives) if (d.until !== null) times.push(d.until);
    const future = times.filter(t=>t>s.t);
    return future.length ? Math.min(...future) : null;
  }
  function advance(s) {
    const next = nextEvent(s);
    check(next !== null, "当前没有可等待的事件，请派工。");
    s.t = next;
    settle(s);
  }
  function apply(s, command) {
    check(typeof command === "string", "Expected a command");
    command = command.trim().split(/\s+/).join(" ");
    check(choices(view(s)).includes(command), "Unavailable command at t=" + s.t + ": " + command);
    const t = s.t;
    const [verb, which, item] = command.split(" ");
    if (verb === "wait") advance(s);
    else {
      const d = s.drives.find(x=>x.id === which);
      if (verb === "read") {
        const j = s.jobs.find(x=>x.id === item);
        j.status = "seeking";
        d.job = item;
        d.phase = "seek";
        d.until = t + Math.abs(d.head - j.pos) * s.scene.params.seek;
        span(s, d.id, "seek", item, d.until);
        note(s, "seek-start", item + " on " + d.id);
        if (d.until === t) settle(s);
      } else {
        if (verb === "mount") { d.tape = item; s.mounts++; }
        else s.unloads++;
        d.phase = verb;
        d.until = t + s.scene.params[verb];
        s.arm = {op:verb, drive:d.id, tape:d.tape, start:t, end:d.until};
        span(s, "ARM", verb, d.tape + "/" + d.id, d.until);
        span(s, d.id, verb, d.tape, d.until);
        note(s, verb + "-start", d.id + " " + d.tape);
      }
    }
    s.log.push({t, command});
    return s;
  }

  function policy(v, mode) {
    check(mode === "fifo" || mode === "batch", "Policy must be fifo or batch");
    if (v.done) return null;
    const ready = v.jobs.filter(j=>j.status === "queued");
    const queue = ready.slice();
    const order = new Map(ready.map((j,i)=>[j.id,i]));
    const fifo = (a,b) => a.at-b.at || order.get(a.id)-order.get(b.id);
    const loaded = new Set(v.drives.map(d=>d.tape));
    const counts = new Map();
    for (const j of ready) counts.set(j.tape, (counts.get(j.tape) || 0) + 1);
    queue.sort((a,b) => {
      if (mode === "fifo") return fifo(a,b);
      const aOld = v.t - a.at >= v.params.aging;
      const bOld = v.t - b.at >= v.params.aging;
      if (aOld || bOld) return Number(bOld) - Number(aOld) || fifo(a,b);
      return counts.get(b.tape)-counts.get(a.tape) ||
        Number(loaded.has(b.tape))-Number(loaded.has(a.tape)) || fifo(a,b);
    });
    const available = choices(v);
    const findRead = j => available.find(c=>c.startsWith("read ") && c.split(" ")[2] === j.id);
    const useful = new Set(ready.map(j=>j.tape));
    for (const j of queue) {
      const read = findRead(j);
      if (read) return read;
      if (loaded.has(j.tape) || v.arm) continue;
      const mount = available.find(c=>c.startsWith("mount ") && c.split(" ")[2] === j.tape);
      if (mount) return mount;
      const victims = v.drives.filter(d=>d.phase === "idle" && d.tape);
      // A mounted queue with higher rank keeps its drive. Ties use stable D1/D2 order.
      const rank = tape => queue.findIndex(x=>x.tape === tape);
      victims.sort((a,b)=>Number(useful.has(a.tape))-Number(useful.has(b.tape)) ||
        rank(b.tape)-rank(a.tape));
      if (victims.length) return "unload " + victims[0].id;
    }
    return "wait";
  }

  function run(s, mode) {
    let steps = 0;
    while (!view(s).done) {
      check(steps++ < 20000, "Policy exceeded 20000 actions");
      apply(s, policy(view(s), mode));
    }
    return s;
  }
  function save(s) {
    return JSON.parse(JSON.stringify({version:1, scene:s.scene, actions:s.log}));
  }
  function replay(record, count) {
    check(record && record.version === 1 && Array.isArray(record.actions), "Invalid recording");
    if (count === undefined) count = record.actions.length;
    check(Number.isSafeInteger(count) && count >= 0 && count <= record.actions.length,
      "Checkpoint out of range");
    const s = start(record.scene);
    for (const a of record.actions.slice(0,count)) {
      check(a && a.t === s.t, "Recorded timestamp differs at action " + s.log.length);
      apply(s,a.command);
    }
    return s;
  }
  function checkpoints(record) {
    const s = start(record.scene);
    const result = [];
    for (let i=0; i<record.actions.length; i++) {
      const a = record.actions[i];
      check(a.t === s.t, "Invalid checkpoint timestamp");
      const legal = choices(view(s));
      if (legal.some(x=>x!==a.command)) {
        result.push({index:i,t:s.t,original:a.command,choices:legal.filter(x=>x!==a.command)});
      }
      apply(s,a.command);
      if (s.jobs.some(j=>j.late !== null)) break;
    }
    return result;
  }
  function fork(record, index, replacement, mode) {
    const s = replay(record,index);
    check(record.actions[index] && record.actions[index].command !== replacement,
      "Choose a different decision");
    apply(s,replacement);
    return run(s,mode);
  }
  function stats(s) {
    const jobs = view(s).jobs.map(j=>({id:j.id, at:j.at, due:j.due, first:j.first, end:j.end,
      miss:j.late, wait:j.first===null ? null : j.first-j.at,
      tardy:j.end===null ? null : Math.max(0,j.end-j.due)}));
    return {clock:s.t, mounts:s.mounts, unloads:s.unloads,
      longest:Math.max(0,...jobs.filter(j=>j.wait!==null).map(j=>j.wait)),
      missed:jobs.filter(j=>j.miss!==null).length, jobs};
  }
  function compare(a,b) {
    const A=stats(a), B=stats(b);
    let i=0;
    while (i<a.log.length && i<b.log.length && a.log[i].t===b.log[i].t &&
           a.log[i].command===b.log[i].command) i++;
    const other=new Map(B.jobs.map(j=>[j.id,j]));
    const jobs=A.jobs.map(j=>{
      const k=other.get(j.id);
      return {id:j.id, before:j, after:k || null,
        waitDelta:k && k.wait!==null && j.wait!==null ? k.wait-j.wait : null,
        endDelta:k && k.end!==null && j.end!==null ? k.end-j.end : null};
    });
    return {index:i, before:a.log[i] || null, after:b.log[i] || null, jobs};
  }

  function parseCSV(source, tapes, params, name="CSV shift") {
    check(typeof source === "string","CSV must be text");
    const lines=source.trim().replace(/^\uFEFF/,"").split(/\r?\n/).filter(line=>line.trim());
    const header="id,at,tape,pos,size,due";
    check(lines[0] && lines[0].split(",").map(s=>s.trim()).join(",")===header,
      "CSV header must be " + header);
    const jobs=lines.slice(1).map((line,i)=>{
      const values=line.split(",").map(s=>s.trim());
      check(values.length===6,"Expected six columns on CSV line "+(i+2));
      for (const k of [1,3,4,5]) check(/^\d+$/.test(values[k]),"Expected integer on CSV line "+(i+2));
      return {id:values[0],at:Number(values[1]),tape:values[2],pos:Number(values[3]),
        size:Number(values[4]),due:Number(values[5])};
    });
    return normalize({name,tapes,params,jobs});
  }
  return {normalize,start,view,choices,apply,policy,run,save,replay,checkpoints,fork,stats,compare,parseCSV};

}
if (typeof module !== "undefined" && module.exports) module.exports = createSpoolShift();
