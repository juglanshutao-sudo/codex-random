/* Isotope Urn · deterministic rules, shared by the offline browser and Node. */
"use strict";
const Urn = (() => {
  const types = ["Amber", "Azure", "Pearl"];
  const filters = [{name:"Amber lens",target:0},{name:"Pearl lens",target:2}];
  const cases = [
    {name:"The Estuary", code:"ES", place:"Brackish shelf", profiles:["Delta","Shoal","Atoll"], mixes:[[7,3,2],[2,7,3],[3,2,7]]},
    {name:"The Moraine", code:"MO", place:"Glacial basin", profiles:["Talus","Esker","Cirque"], mixes:[[6,4,2],[6,1,5],[2,6,4]]},
    {name:"The Abyss", code:"AB", place:"Abyssal plain", profiles:["Rift","Vent","Trench"], mixes:[[5,5,2],[4,3,5],[2,5,5]]}
  ];
  function generator(seed) {
    let h = 2166136261;
    for (const c of seed) h = Math.imul(h ^ c.charCodeAt(0), 16777619);
    return () => {
      h = (h + 0x6D2B79F5) | 0;
      let n = Math.imul(h ^ h >>> 15, 1 | h);
      n ^= n + Math.imul(n ^ n >>> 7, 61 | n);
      return ((n ^ n >>> 14) >>> 0) / 4294967296;
    };
  }
  function sealed(seed, round) {
    const random = generator(seed + "/" + round);
    const truth = Math.floor(random()*3);
    const deck = cases[round].mixes[truth].flatMap((n,i)=>Array(n).fill(i));
    for (let i = deck.length - 1; i > 0; i--) {
      const j = Math.floor(random()*(i+1));
      [deck[i],deck[j]] = [deck[j],deck[i]];
    }
    return {truth, deck};
  }
  function start(seed) {
    if (typeof seed !== "string" || !/^[A-Za-z0-9_-]{1,32}$/.test(seed)) throw Error("Use 1–32 letters, digits, dashes or underscores for the seed.");
    return {version:1,seed,round:0,credits:3,scans:[],results:[],events:[]};
  }
  function maskFor(filter, hit) {
    const bit = 1 << filters[filter].target;
    return hit ? bit : 7 ^ bit;
  }
  function likelihood(mix, masks) {
    let states = new Map([[mix.join(","),1]]);
    for (const [j,mask] of masks.entries()) {
      const next = new Map();
      for (const [key,weight] of states) {
        const counts = key.split(",").map(Number);
        for (let i=0;i<3;i++) {
          if (!(mask & (1<<i)) || !counts[i]) continue;
          const w = weight*counts[i]/(12-j);
          counts[i]--;
          const k = counts.join(",");
          next.set(k,(next.get(k)||0)+w);
          counts[i]++;
        }
      }
      states=next;
    }
    return [...states.values()].reduce((a,b)=>a+b,0);
  }
  function masks(scans) {
    return scans.map(s=>s.assay == null ? maskFor(s.filter,s.hit) : 1 << s.assay);
  }
  function belief(round, observations) {
    const weights=cases[round].mixes.map(m=>likelihood(m, observations));
    const total=weights.reduce((a,b)=>a+b,0);
    return weights.map(w=>w/total);
  }

  function entropy(probs) {
    return -probs.reduce((sum,p)=>sum+(p ? p*Math.log2(p) : 0),0);
  }
  // Joint weights share the same prior and evidence denominator. The two branches
  // partition every possible next grain, even after an earlier split was assayed.
  function forecast(round,observations) {
    if(observations.length>=12)return [];
    const recipes=cases[round].mixes;
    const weights=recipes.map(recipe=>likelihood(recipe,observations));
    const total=weights.reduce((a,b)=>a+b,0);
    const priorEntropy=entropy(weights.map(w=>w/total));
    return filters.map((_,i)=>{
      const hits=recipes.map(recipe=>likelihood(recipe,[...observations,maskFor(i,true)]));
      const misses=weights.map((w,j)=>Math.max(0,w-hits[j]));
      let remainingEntropy=0;
      for(const branch of [hits,misses]){
        const mass=branch.reduce((a,b)=>a+b,0);
        if(mass>0)remainingEntropy+=(mass/total)*entropy(branch.map(w=>w/mass));
      }
      return {hit:hits.reduce((a,b)=>a+b,0)/total,gain:Math.max(0,priorEntropy-remainingEntropy)};
    });
  }
  const closed = s=>s.results.length>s.round;
  function apply(s, event) {
    if (!event || typeof event!=="object" || !Number.isInteger(event.arg)) throw Error("Invalid replay action.");
    const {kind,arg}=event;
    const spec=sealed(s.seed,s.round);
    if (kind==="advance") {
      if (arg!==0 || !closed(s) || s.round===cases.length-1) throw Error("The next specimen is unavailable.");
      s.round++;
      s.scans=[];
    } else {
      if (closed(s)) throw Error("This specimen has already been filed.");
      if (kind==="scan") {
        if (![0,1].includes(arg) || s.scans.length===12) throw Error("No scan is available.");
        s.scans.push({filter:arg,hit:spec.deck[s.scans.length]===filters[arg].target,assay:null});
      } else if (kind==="assay") {
        const obs=s.scans[arg];
        if (!s.credits || !obs || obs.assay!==null || obs.hit) throw Error("Choose an unresolved split reading and an available assay.");
        obs.assay=spec.deck[arg];
        s.credits--;
      } else if (kind==="file") {
        if (arg<0 || arg>2 || !s.scans.length) throw Error("Scan one grain and select a profile before filing.");
        const right=arg===spec.truth;
        const assays=s.scans.filter(obs=>obs.assay!==null).length;
        const points=right ? 160-4*s.scans.length-15*assays : 0;
        s.results.push({choice:arg,truth:spec.truth,right,points,draws:s.scans.length,assays});
      } else throw Error("Unknown replay action.");
    }
    s.events.push({kind,arg});
    return s;
  }
  function read(record) {
    if (!record || record.version!==1 || !Array.isArray(record.events) || record.events.length>44) throw Error("Unsupported or oversized field record.");
    const state=start(record.seed);
    for (const event of record.events) apply(state,event);
    return state;
  }
  function record(s) { return {version:1,seed:s.seed,events:s.events.map(e=>({...e}))}; }
  return {types,filters,cases,start,sealed,likelihood,masks,belief,forecast,closed,apply,read,record};
})();
if (typeof module!=="undefined" && module.exports) module.exports=Urn;
