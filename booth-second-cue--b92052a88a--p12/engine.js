/* Deterministic projection transport. One sample per audience tick at 24 fps. */
(function (root) {
  'use strict';
  const films = [
    {id:'ferry', name:'The Last Ferry', place:'Harbour at dusk', lengths:[196,184,92], gaps:[80,84], pickup:[16,24], throw:6, target:80,
     words:["The light is still on.","Then we can cross."], split:[0.56,0.52]},
    {id:'mail', name:'The Night Post', place:'Mountain mail line', lengths:[182,204,99], gaps:[74,88], pickup:[24,12], throw:7, target:85,
     words:["One letter left.","Take the night train."], split:[0.55,0.49]},
    {id:'glass', name:'Under Glass', place:'Botanic observatory', lengths:[208,185,108], gaps:[90,78], pickup:[12,28], throw:5, target:90,
     words:["Did you hear the rain?","The leaves remember."], split:[0.49,0.58]}
  ];
  const fps = 24;
  const stepped = (ms) => Math.floor(ms * fps / 1000 + 1e-9);
  function position(mount,tick) {
    if (mount.start === null) return -mount.leader;
    const age = Math.max(0,tick - mount.start);
    return -mount.leader + Math.floor(Math.min(age,mount.pickup)/2) + Math.max(0,age - mount.pickup);
  }
  function state(film) {
    return {film, t:0, reel:0, mounts:[{start:0,leader:0,pickup:0}], pending:null, rows:[], joins:[], actions:[], done:false};
  }
  function incoming(s) {
    const r = s.reel + 1;
    if (r >= s.film.lengths.length) return null;
    if (!s.mounts[r]) s.mounts[r] = {start:null,leader:72,pickup:s.film.pickup[r-1]};
    return s.mounts[r];
  }
  function command(s,kind,value) {
    const m = incoming(s);
    if (s.done || !m || s.pending !== null) return false;
    if (kind === 'leader') {
      if (m.start !== null || !Number.isInteger(value) || value < 36 || value > 96) return false;
      m.leader = value;
    } else if (kind === 'motor') {
      if (m.start !== null) return false;
      m.start = s.t;
    } else if (kind === 'throw') {
      if (m.start === null) return false;
      s.pending = s.t + s.film.throw;
    } else return false;
    const action = {tick:s.t,kind};
    if (kind === 'leader') action.value = value;
    s.actions.push(action);
    return true;
  }
  function cue(f,r,p) {
    if (r >= f.lengths.length-1) return '';
    const end = f.lengths[r];
    if (p >= end-f.gaps[r] && p < end-f.gaps[r]+4) return 'motor';
    if (p >= end-f.throw && p < end-f.throw+4) return 'throw';
    return '';
  }
  function frame(s,r,p) {
    const length = s.film.lengths[r];
    return {tick:s.t,reel:r,pos:p,valid:p>=0 && p<length,mark:cue(s.film,r,p)};
  }
  function step(s) {
    if (s.done) return;
    const r = s.reel, f = s.film;
    let p = position(s.mounts[r],s.t);
    if (r < f.lengths.length-1) {
      const m = incoming(s);
      const unattended = s.pending===null && p>=f.lengths[r]+24;
      if (unattended || (s.pending!==null && s.pending===s.t)) {
        if (m.start === null) m.start = s.t;
        s.joins.push({from:r,tick:s.t,auto:unattended,start:m.start,leader:m.leader,
          outgoing:p,incoming:position(m,s.t)});
        s.pending = null;
        s.reel++;
        p = position(m,s.t);
      }
    }
    if (s.reel===f.lengths.length-1 && p>=f.lengths[s.reel]) {s.done=true;return;}
    s.rows.push(frame(s,s.reel,p));
    s.t++;
  }
  function summary(s, speech) {
    const counts=s.film.lengths.map(n=>new Uint16Array(n));
    let blank=0, repeated=0, missing=0, lostVoice=0;
    for (const row of s.rows) {
      if (!row.valid) {blank++;continue;}
      if (counts[row.reel][row.pos]++) repeated++;
    }
    counts.forEach((seq,r)=>seq.forEach((count,p)=>{
      if (!count) {
        missing++;
        if (speech?.[r]?.some(v=>p>=v.start && p<v.end)) lostVoice++;
      }
    }));
    const rescues=s.joins.filter(j=>j.auto).length;
    const score=Math.max(0,100-2*missing-blank-repeated-2*lostVoice-10*rescues);
    return {score,win:score>=s.film.target && rescues===0,missing,blank,repeated,lostVoice,rescues};
  }
  // Partition the actual audience trace at each physical shutter crossing.
  // Split unseen middle-reel frames at its entry position so no loss is counted twice.
  function diagnose(s,speech) {
    const side=()=>({blank:0,missing:0,voice:0,repeated:0,edge:null});
    const joins=s.joins.map(j=>({...j,out:side(),into:side()}));
    const seen=s.film.lengths.map(n=>new Set());
    for(const row of s.rows){
      const entry=joins[row.reel-1]?.into, exit=joins[row.reel]?.out;
      if(!row.valid){
        const side=row.pos<0?entry:exit;
        if(side)side.blank++;
      }else{
        if(entry && entry.edge===null)entry.edge=row.pos;
        if(exit)exit.edge=row.pos;
        if(seen[row.reel].has(row.pos) && entry)entry.repeated++;
        seen[row.reel].add(row.pos);
      }
    }
    for(const [r,length] of s.film.lengths.entries()){
      const entry=joins[r-1],exit=joins[r];
      for(let p=0;p<length;p++){
        if(seen[r].has(p))continue;
        const side=entry && p<entry.incoming?entry.into:exit?.out;
        if(!side)continue;
        side.missing++;
        if(speech?.[r]?.some(v=>p>=v.start && p<v.end))side.voice++;
      }
    }
    return joins;
  }
  function serialize(s) {return {format:'second-cue/1',film:s.film.id,actions:s.actions.map(a=>({...a}))};}
  function replay(record) {
    if (!record || record.format!=='second-cue/1' || !Array.isArray(record.actions) || record.actions.length>2000)
      throw Error('Expected a second-cue/1 record with up to 2,000 actions.');
    const film=films.find(f=>f.id===record.film);
    if (!film) throw Error('Unknown film.');
    const s=state(film);
    let i=0;
    while (!s.done && s.t<2000) {
      while (i<record.actions.length && record.actions[i]?.tick===s.t) {
        const a=record.actions[i++];
        if (!command(s,a.kind,a.value)) throw Error('Impossible '+String(a.kind)+' at tick '+s.t+'.');
      }
      step(s);
    }
    if (i!==record.actions.length || !s.done) throw Error('Actions must use ordered integer ticks inside this show.');
    return s;
  }
  function endTick(s,r) {
    const m=s.mounts[r];
    return m.start + m.leader + m.pickup/2 + s.film.lengths[r];
  }
  function rehearsalSettings(s,r) {
    const j=s.joins[r],end=endTick(s,r);
    return {leader:j.leader,motorLead:j.auto?s.film.gaps[r]:end-j.start,
      throwLead:j.auto?s.film.throw:end-(j.tick-s.film.throw)};
  }
  // Rebuild a complete show. Following commands retain their reel-local timing.
  // A new shutter crossing must still leave the other join independently attainable.
  function rehearse(s,r,settings,speech) {
    if(!s.done || !Number.isInteger(r) || !s.joins[r])throw Error('Choose a completed join.');
    const {leader,motorLead,throwLead}=settings;
    if(![leader,motorLead,throwLead].every(Number.isInteger) || leader<36 || leader>96)
      throw Error('Use whole frame counts and a leader between 36 and 96.');
    const end=endTick(s,r), motor=end-motorLead, trigger=end-throwLead, cut=trigger+s.film.throw;
    const earliest=r===0?0:s.joins[r-1].tick+1;
    if(motor<earliest || trigger<motor || trigger>end+24)
      throw Error('The gate must be free before motor start. Throw after the motor starts and before safety takeover.');
    const change=motor+leader+s.film.pickup[r]/2-(s.mounts[r+1].start+s.mounts[r+1].leader+s.mounts[r+1].pickup/2);
    const actions=[];
    for(const a of s.actions){
      const owner=s.joins.filter(j=>j.tick<a.tick).length;
      if(owner===r)continue;
      let tick=a.tick;
      if(owner>r){
        tick+=change;
        if(a.kind==='leader')tick=Math.max(tick,cut+1);
        if(tick<=cut)throw Error('This throw leaves too little time to preserve the following join.');
      }
      actions.push({...a,tick});
    }
    actions.push({tick:motor,kind:'leader',value:leader},{tick:motor,kind:'motor'},{tick:trigger,kind:'throw'});
    actions.sort((a,b)=>a.tick-b.tick);
    const trial=replay({format:'second-cue/1',film:s.film.id,actions});
    const old=diagnose(s,speech), next=diagnose(trial,speech);
    const other=1-r;
    if(next[r].auto || next[r].tick!==cut || next[r].start!==motor ||
       old[other].auto!==next[other].auto || old[other].incoming!==next[other].incoming ||
       old[other].outgoing!==next[other].outgoing ||
       JSON.stringify([old[other].out,old[other].into])!==JSON.stringify([next[other].out,next[other].into]))
      throw Error('These timings would alter the other join. Choose a closer take.');
    return trial;
  }
  const api={films,fps,stepped,position,state,incoming,command,cue,step,summary,diagnose,serialize,replay,endTick,rehearsalSettings,rehearse};
  if (typeof module!=='undefined' && module.exports) module.exports=api;
  else root.Booth=api;
})(globalThis);
