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
  const api={films,fps,stepped,position,state,incoming,command,cue,step,summary,serialize,replay};
  if (typeof module!=='undefined' && module.exports) module.exports=api;
  else root.Booth=api;
})(globalThis);
