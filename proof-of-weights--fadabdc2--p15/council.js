/* Pure council rules, also loaded by the independent verification harness. */
(function (root) {
  'use strict';
  const orders = [[0,1,2],[0,2,1],[1,0,2],[1,2,0],[2,0,1],[2,1,0]];
  const pairs = [[0,1],[0,2],[1,2]];
  const wards = ['Quay','Bank','Rise'];
  const scenes = [
    { title:'Before the first ferry', site:'The lower harbour', time:'06:10', scene:'ferry',
      intro:'Three crews wait at the quay. One will set the ferry running, one will light the steps, and one will lift the cargo. Decide which ward gets each crew.',
      works:['Ferry','Lamps','Crane'], uses:['Restart the crossing','Light the stairways','Lift the freight'],
      motions:6, opening:[0,4], outcomes:[
        'The first sailing slips away. The crews go back to the hiring hall with their tools still tied.',
        'Some crews start work. At the next tide the clerk must return for the wards still waiting.',
        'A chain rattles off the bollard. The harbour opens with every crew accounted for.'] },
    { title:'The high-water line', site:'The catchment', time:'14:40', scene:'water',
      intro:'Salt water has crossed the gauge. Three public works can hold the line through winter. Each ward will take one into its care.',
      works:['Pump','Sluice','Cistern'], uses:['Drain the cellars','Control the inlet','Store the rain'],
      motions:6, opening:[0], outcomes:[
        'The water mark climbs past the chalk line while unsigned work orders lie on the table.',
        'The first work party leaves. A second committee will have to finish the agreement.',
        'The inlet shuts on time. On the dry side of the gate, the wards set their marks.'] },
    { title:'When the bells return', site:'The winter assembly', time:'19:25', scene:'bells',
      intro:'The town has saved three evening services. Give each a permanent home before the bell ends the winter assembly.',
      works:['Kitchen','Clinic','School'], uses:['Serve evening meals','Staff a night clinic','Teach after dark'],
      motions:7, opening:[], outcomes:[
        'The last bell sounds into shuttered streets. The service committee will meet again in spring.',
        'A light comes on in part of the town. The minutes record an assembly divided.',
        'Supper, care and lessons all have a home. The bell rings once for each open door.'] }
  ];
  function result(world, charter) {
    const ranks = world.map((order, w) => orders[order].indexOf(charter[w]) + 1);
    const first = ranks.filter(n => n === 1).length;
    const signatures = ranks.filter(n => n <= 2).length;
    return {ranks, first, signatures, level:signatures === 3 && first >= 2 ? 2 : signatures >= 2 ? 1 : 0};
  }
  const pool = [];
  for (let a=0;a<6;a++) for (let b=0;b<6;b++) for (let c=0;c<6;c++) {
    const world=[a,b,c];
    if (orders.some(o => result(world,o).level === 2)) pool.push(world);
  }
  function tally(world, question) {
    const [left,right] = pairs[question % 3];
    return pairs[Math.floor(question/3)].filter(w => orders[world[w]].indexOf(left) < orders[world[w]].indexOf(right)).length;
  }
  function candidates(log) {
    return pool.filter(w => log.every(q => tally(w,q.id) === q.left));
  }
  function challenge(log, charter) {
    const supports=[], counters=[];
    for(const world of candidates(log)){
      const bucket=result(world,charter).level===2 ? supports : counters;
      bucket.push(world);
    }
    return {supports,counters};
  }
  function selectWorld(seed, act) {
    // Mix all seed bits before taking an index in the finite chamber.
    let hash = (seed ^ Math.imul(act + 1, 0x9e3779b9)) >>> 0;
    hash = Math.imul(hash ^ (hash >>> 16), 0x21f0aaad);
    hash = Math.imul(hash ^ (hash >>> 15), 0x735a2d97);
    return pool[((hash ^ (hash >>> 15)) >>> 0) % pool.length];
  }
  function newState(seed) {
    return {version:1, seed:seed>>>0, act:0, history:[], asked:[], draft:[0,1,2], picked:[0,0], tab:'hearing', filed:false, ended:false};
  }
  function evidence(s) {
    return [...scenes[s.act].opening, ...s.asked].map(id => ({id, left:tally(selectWorld(s.seed, s.act),id)}));
  }
  function remaining(s) {return scenes[s.act].motions - s.asked.length;}
  function ask(s,id) {
    if (s.filed || s.ended || !Number.isInteger(id) || id<0 || id>8 || remaining(s)<=0 || evidence(s).some(o => o.id===id)) return false;
    s.asked.push(id);
    return true;
  }
  function assign(s,ward,work) {
    if (s.filed || s.ended || ![0,1,2].includes(ward) || ![0,1,2].includes(work)) return false;
    const other=s.draft.indexOf(work);
    [s.draft[other],s.draft[ward]]=[s.draft[ward],s.draft[other]];
    return true;
  }
  function filing(s) {
    const profile=selectWorld(s.seed,s.act), viable=candidates(evidence(s));
    const outcome=result(profile,s.draft);
    return {...outcome, act:s.act, profile:[...profile], charter:[...s.draft], spent:s.asked.length,
      minutes:evidence(s), compatible:viable.length, strong:viable.filter(w=>result(w,s.draft).level===2).length};
  }
  function file(s) {
    if (s.filed || s.ended) return false;
    s.history.push(filing(s)); s.filed=true; s.tab='verdict'; return true;
  }
  function next(s) {
    if (!s.filed || s.ended) return false;
    if (s.act===2) {s.ended=true; s.tab='archive'; return true;}
    s.act++; s.asked=[]; s.draft=[0,1,2]; s.picked=[0,0]; s.filed=false; s.tab='hearing'; return true;
  }
  function saveValid(s) {
    return s && s.version===1 && Number.isInteger(s.seed) && s.seed>=0 && s.seed<=4294967295 &&
      [0,1,2].includes(s.act) && Array.isArray(s.asked) && new Set(s.asked).size===s.asked.length &&
      s.asked.length<=scenes[s.act].motions && s.asked.every(i=>Number.isInteger(i)&&i>=0&&i<=8&&!scenes[s.act].opening.includes(i)) &&
      Array.isArray(s.draft) && orders.some(o=>String(o)===String(s.draft)) && Array.isArray(s.picked) && s.picked.length===2 && s.picked.every(i=>[0,1,2].includes(i)) &&
      typeof s.filed==='boolean' && typeof s.ended==='boolean' && (!s.ended || (s.filed && s.act===2)) &&
      (s.ended?s.tab==='archive':s.filed?s.tab==='verdict':['hearing','evidence','draft'].includes(s.tab)) &&
      Array.isArray(s.history) && s.history.length===s.act+Number(s.filed) &&
      s.history.every((h,i)=>h && h.act===i && [0,1,2].includes(h.level) && Array.isArray(h.charter) && orders.some(o=>String(o)===String(h.charter)) &&
          Array.isArray(h.profile) && h.profile.length===3 && h.profile.every(x=>Number.isInteger(x)&&x>=0&&x<6) &&
          Array.isArray(h.ranks) && h.ranks.length===3 && h.ranks.every(x=>[1,2,3].includes(x)) &&
          Number.isInteger(h.strong) && Number.isInteger(h.compatible) && Number.isInteger(h.spent));
  }
  const api={orders,pairs,wards,scenes,pool,tally,result,candidates,challenge,selectWorld,newState,evidence,remaining,ask,assign,filing,file,next,saveValid};
  if (typeof module !== 'undefined') module.exports=api; else root.Council=api;
})(globalThis);
