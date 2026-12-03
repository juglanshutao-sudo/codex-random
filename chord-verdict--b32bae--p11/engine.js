'use strict';
// QMK 0.27.0 ordinary-key subset. Time is an integer millisecond after capture start.
(function (root) {
  const codes = [...'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789', 'Tab','Esc','Space','Enter','Backspace'];
  const isTime = t => Number.isInteger(t) && t >= 0 && t <= 60000;
  const subset = (a,b) => a.every(k => b.includes(k));
  function validate(s) {
    if (!s || !['default','strict'].includes(s.mode)) throw Error('mode 请选择 default 或 strict。');
    if (!Number.isInteger(s.term) || s.term < 1 || s.term > 500) throw Error('窗口须为 1 至 500 毫秒的整数。');
    if (!Array.isArray(s.rules) || s.rules.length < 1 || s.rules.length > 2) throw Error('请定义一或两条规则。');
    s.rules.forEach((r,i) => {
      if (!r || !Array.isArray(r.keys) || ![2,3].includes(r.keys.length) ||
          !r.keys.every(k=>codes.includes(k)) || new Set(r.keys).size !== r.keys.length ||
          !codes.includes(r.action)) throw Error('第 '+(i+1)+' 条规则需要两或三个不同普通键和一个有效输出。');
      s.rules.slice(0,i).forEach(p => {
        if (subset(p.keys,r.keys) && subset(r.keys,p.keys)) throw Error('两条规则的键集相同。');
        if (p.keys.some(k=>r.keys.includes(k)) && !subset(p.keys,r.keys) && !subset(r.keys,p.keys)) throw Error('交叠规则必须成包含关系。');
      });
    });
    if (!Array.isArray(s.events) || !s.events.length || s.events.length>128) throw Error('请输入 1 至 128 个按键事件。');
    const down = new Set();
    s.events.forEach((e,i) => {
      const at = '第 '+(i+1)+' 个事件';
      if (!e || !isTime(e.t) || !codes.includes(e.key) || !['down','up'].includes(e.edge)) throw Error(at+'的时间、键码或方向无效。');
      if (i && e.t < s.events[i-1].t) throw Error(at+'时间早于前一事件。');
      if ((e.edge==='down') === down.has(e.key)) throw Error(at+'的 '+e.key+' 出现重复按下或无对应按下的释放。');
      if (e.edge==='down') down.add(e.key); else down.delete(e.key);
    });
    return s;
  }
  function simulate(session, trace=true) {
    const s=validate(session), states=s.rules.map(r=>({...r, held:new Set(), active:false, disabled:false}));
    let pending=[], ready=[], timer=null, longest=0, now=0, notes=[];
    const output=[], steps=[];
    const send=(key,edge,kind)=>output.push({t:now,key,edge,kind});
    const name=c=>c.keys.join('+');
    function reset() {
      longest=0;
      states.forEach(c=>{ if (!c.active) { c.held.clear(); c.disabled=false; } });
    }
    function flush() {
      const markers=pending.map(e=>({key:e.key, kind:'key'}));
      for (const c of ready) {
        if (c.disabled) continue;
        const seen=new Set();
        for (let i=0;i<pending.length;i++) {
          const key=pending[i].key;
          if (!c.keys.includes(key)) continue;
          seen.add(key);
          if (seen.size===c.keys.length) {
            markers[i]={key:c.action,kind:'combo'};
            c.active=true; c.disabled=true;
            notes.push(name(c)+' 提交 '+c.action);
            break;
          }
          markers[i]=null;
        }
      }
      for (const m of markers) if (m) send(m.key,'down',m.kind);
      const ordinary=markers.filter(m=>m && m.kind==='key');
      if (ordinary.length) notes.push('依次转发 '+ordinary.map(m=>m.key).join('、'));
      states.forEach(c=>{ if (!c.active && !c.disabled && c.held.size) notes.push(name(c)+' 未齐，清除候选'); });
      ready=[]; pending=[]; reset();
    }
    function snapshot(label,source) {
      if (!trace) return;
      steps.push({t:now,label,source,timer,window:longest,buffer:pending.map(e=>e.key),sent:output.length,
        candidates:states.map(c=>({keys:name(c),held:[...c.held],state:c.active?'触发':c.disabled?'淘汰':ready.includes(c)?'就绪':c.held.size?'收集中':'空闲'})),
        notes:notes.slice()});
    }
    function scanUntil(t) {
      if (timer===null) return;
      const due=Math.max(now+1,timer+longest+1);
      if (due>t) return;
      now=due; notes=['计时超过窗口，处理缓冲']; flush(); timer=null;
      snapshot('窗口结算',null);
    }
    s.events.forEach((e,idx) => {
      scanUntil(e.t); now=e.t; notes=[];
      let consumed=false;
      for (const c of states) {
        if (!c.keys.includes(e.key)) continue;
        let part=!c.disabled;
        if (e.edge==='down' && part) {
          if (!c.active) { c.held.add(e.key); longest=s.term; }
          if (c.held.size===c.keys.length) {
            if (timer!==null && now-timer>s.term) {
              c.disabled=true; notes.push(name(c)+' 超窗淘汰');
            } else {
              for (const other of ready.slice()) {
                if (!other.keys.some(k=>c.keys.includes(k))) continue;
                const loser=other.keys.length<=c.keys.length ? other : c;
                loser.disabled=true;
                notes.push(name(loser)+' 被更长组合抑制');
                if (loser===c) break;
                ready=ready.filter(x=>x!==loser);
              }
              if (!c.disabled) {ready.push(c); notes.push(name(c)+' 就绪，等待裁决');}
            }
          }
        } else {
          if (!c.active && c.held.size===c.keys.length) {
            if (c.disabled) {ready=ready.filter(x=>x!==c); part=false;}
          } else if (c.active && c.held.has(e.key)) {
            part=true;
            if (c.held.size===1) {send(c.action,'up','combo'); c.active=false; notes.push('末键释放，送出 '+c.action+' ↑');}
          } else {part=false;}
          c.held.delete(e.key);
        }
        consumed ||= part;
      }
      if (e.edge==='down' && consumed) {
        if (s.mode==='default' || timer===null) timer=now;
        pending.push(e); notes.push(e.key+' 进入缓冲');
      } else {
        const prepared=ready.length>0;
        flush(); if (!prepared) timer=null;
        if (!consumed) {send(e.key,e.edge,'key'); notes.push('转发 '+e.key+(e.edge==='down'?' ↓':' ↑'));}
      }
      snapshot(e.key+(e.edge==='down'?' ↓':' ↑'),idx);
    });
    scanUntil(now+s.term+1);
    return {output,steps};
  }
  function move(s,index,t) {
    const events=s.events.map((e,i)=>({...e,t:i===index?t:e.t,i})).sort((a,b)=>a.t-b.t || a.i-b.i);
    const next=events.findIndex(e=>e.i===index);
    return {session:validate({...s,events:events.map(({i,...event})=>event)}),index:next};
  }
  const signature=out=>out.map(o=>o.kind+'/'+o.key+'/'+o.edge).join(',');
  function boundary(s,index,radius=200) {
    const center=s.events[index].t;
    const current=simulate(s,false).output;
    const sig=signature(current);
    for (let d=1;d<=radius;d++) for (const sign of [-1,1]) {
      const t=center+sign*d;
      if (!isTime(t)) continue;
      let next, prev;
      try { next=move(s,index,t); prev=move(s,index,t-sign); } catch {continue;}
      const output=simulate(next.session,false).output;
      const before=simulate(prev.session,false).output;
      if (signature(output)!==sig && signature(before)===sig) {
        return [{t:t-sign,output:before},{t,output}].sort((a,b)=>a.t-b.t);
      }
    }
    return null;
  }
  const api={codes,validate,simulate,move,boundary};
  if (typeof module!=='undefined' && module.exports) module.exports=api;
  else root.Chord=api;
})(globalThis);
