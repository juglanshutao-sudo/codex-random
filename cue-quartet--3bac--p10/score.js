// The score uses displayed count numbers. Four-count phrases occupy [entry,entry+4).
const Quartet = (() => {
  const dancers = ['A', 'B', 'C', 'D'];
  const moves = {
    drop: {name: 'Arm drop', accent: 'arm falls', beat: 2},
    step: {name: 'Side step', accent: 'foot lands', beat: 2},
    turn: {name: 'Half turn', accent: 'shoulder turns', beat: 3},
    reach: {name: 'High reach', accent: 'hand rises', beat: 1}
  };
  const colors = ['#ff9b64','#b79aec','#a9d983','#f3d16c'];
  const home = [[17,67],[38,34],[63,65],[83,30]];
  const cue = (id,dancer,move,source,count,x,y) => ({id,dancer,move,source,count,x,y});
  function study(kind='relay') {
    const score = {format:'cue-quartet/1', title:'Passing current', bpm:92, home:home.map(p=>[...p]), cues:[
      cue('a1','A','drop',null,1,22,57), cue('b1','B','step','a1',0,45,31),
      cue('c1','C','turn','b1',1,64,56), cue('d1','D','reach',null,9,81,29),
      cue('a2','A','turn','c1',0,25,66), cue('b2','B','reach','a2',0,42,42)
    ]};
    if (kind==='unison') {
      score.title='In unison';
      score.cues=dancers.map((d,i)=>cue(d.toLowerCase()+'1',d,'reach',null,5,...home[i]));
    }
    if (kind==='broken') {
      score.title='Broken circuit'; score.cues[0].source='c1'; score.cues[0].count=0;
    }
    return score;
  }
  const integer = (n,min,max) => Number.isInteger(n) && n>=min && n<=max;
  const key = s => typeof s==='string' && /^[a-z][a-z0-9_-]{0,19}$/i.test(s);
  const point = p => Array.isArray(p) && p.length===2 && p.every(n=>integer(n,0,100));
  function validate(s) {
    if (!s || s.format!=='cue-quartet/1') throw Error('Choose a Cue Quartet version 1 score.');
    if (typeof s.title!=='string' || !s.title.trim() || s.title.length>60) throw Error('Score title must contain 1–60 characters.');
    if (!integer(s.bpm,40,200)) throw Error('Tempo must be 40–200 BPM.');
    if (!Array.isArray(s.home) || s.home.length!==4 || !s.home.every(point)) throw Error('Provide four stage positions from 0 to 100.');
    if (!Array.isArray(s.cues) || s.cues.length>64) throw Error('A score can contain up to 64 cues.');
    const seen=new Set();
    for (const c of s.cues) {
      if (!c || !key(c.id) || seen.has(c.id)) throw Error('Cue identifiers must be unique short labels.');
      seen.add(c.id);
      if (!dancers.includes(c.dancer) || typeof c.move!=='string' || !Object.hasOwn(moves,c.move)) throw Error('Unknown dancer or movement.');
      if (c.source!==null && !key(c.source)) throw Error('Cue source is invalid.');
      if (!integer(c.count,c.source===null?1:0,c.source===null?16:4)) throw Error('Count or cue delay is out of range.');
      if (!point([c.x,c.y])) throw Error('Cue destination must be within the stage.');
    }
    return s;
  }
  function resolve(score) {
    validate(score);
    const byId = new Map(score.cues.map(c=>[c.id,c])), starts = new Map(), errors = new Map();
    function error(id,message) {
      if (!errors.has(id)) errors.set(id,[]);
      if (!errors.get(id).includes(message)) errors.get(id).push(message);
    }
    function visit(id, path) {
      if (starts.has(id)) return starts.get(id);
      if (errors.has(id)) return;
      if (path.includes(id)) {
        const ring=path.slice(path.indexOf(id));
        for (const k of ring) error(k,'Cycle: '+[...ring,id].join(' → '));
        return;
      }
      const c=byId.get(id);
      let start=c.count;
      if(c.source!==null) {
        const parent=byId.get(c.source);
        if(!parent) {error(id,'Missing source '+c.source); return}
        const parentStart=visit(parent.id,[...path,id]);
        if(parentStart===undefined) {
          if (!errors.has(id)) error(id,'Waiting on '+parent.id);
          return;
        }
        start=parentStart+moves[parent.move].beat+c.count;
      }
      starts.set(id,start); return start;
    }
    score.cues.forEach(c=>visit(c.id,[]));
    for (const c of score.cues) {
      const start=starts.get(c.id);
      if(start!==undefined && start+4>17) error(c.id,'Ends after count 16');
    }
    const lanes=dancers.map(d=>score.cues.filter(c=>c.dancer===d && starts.has(c.id))
      .sort((a,b)=>starts.get(a.id)-starts.get(b.id) || a.id.localeCompare(b.id)));
    for (const lane of lanes) {
      for (let i=0;i<lane.length;i++) for(let j=i+1;j<lane.length;j++) {
        if(starts.get(lane[j].id)>=starts.get(lane[i].id)+4) break;
        error(lane[i].id,'Overlaps '+lane[j].id); error(lane[j].id,'Overlaps '+lane[i].id);
      }
    }
    return {byId, starts, errors, lanes};
  }
  function sample(score,plan,i,t) {
    let [x,y]=score.home[i];
    for(const c of plan.lanes[i]) {
      const age=t-plan.starts.get(c.id);
      if(age<0) break;
      if(age<4) return {x:x+(c.x-x)*age/4, y:y+(c.y-y)*age/4,c,age};
      x=c.x;y=c.y;
    }
    return {x,y,c:null,age:0};
  }
  // Find the exact closest approach of each pair on their piecewise linear paths.
  // Distances use a normalized square floor, with intentional crossings allowed.
  function proximity(score,plan,threshold=7) {
    if(plan.errors.size) return [];
    const cuts=new Set([1,17]);
    for(const start of plan.starts.values()){cuts.add(start);cuts.add(start+4)}
    const times=[...cuts].sort((a,b)=>a-b), result=[];
    for(let i=0;i<4;i++) for(let j=i+1;j<4;j++){
      let best={distance:Infinity,beat:1};
      for(let k=0;k<times.length-1;k++){
        const a=times[k], b=times[k+1];
        const p=sample(score,plan,i,a), q=sample(score,plan,j,a);
        const r=sample(score,plan,i,b), s=sample(score,plan,j,b);
        const dx=p.x-q.x,dy=p.y-q.y,vx=r.x-s.x-dx,vy=r.y-s.y-dy;
        const v2=vx*vx+vy*vy;
        const t=v2 ? Math.max(0,Math.min(1,-(dx*vx+dy*vy)/v2)) : 0;
        const distance=Math.hypot(dx+t*vx,dy+t*vy);
        if(distance<best.distance)best={distance,beat:a+t*(b-a)};
      }
      if(best.distance<=threshold)result.push({pair:dancers[i]+dancers[j],...best});
    }
    return result.sort((a,b)=>a.beat-b.beat);
  }
  function describe(c,plan) {
    if(c.source===null) return 'Clock · count '+c.count;
    const p=plan.byId.get(c.source);
    return (p?p.dancer+' · '+moves[p.move].accent:'Missing '+c.source)+' ('+c.source+')'+(c.count?' + '+c.count:'');
  }
  return {dancers,moves,colors,home,study,validate,resolve,sample,describe,proximity};
})();
if(typeof module!=='undefined') module.exports=Quartet;
