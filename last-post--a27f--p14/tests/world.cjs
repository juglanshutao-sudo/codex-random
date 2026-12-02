/* Explore every reachable (clock, location, mail) tuple, retaining one witness per ending. */
const assert=require("node:assert/strict");
const fs=require("node:fs"),path=require("node:path"),P=require("../engine.js"),B=P.book;
const key=s=>JSON.stringify([s.time,s.place,s.mail,s.done]);
const queue=[P.fresh()],seen=new Set([key(queue[0])]),endings=new Map(),outcomes=new Set();
let edges=0,active=0,terminal=0,tie=0,midnight=0,transfers=0,missed=0,replays=0,checkedForecast=0;
// Independent time-expanded oracle. Reachable stations are tracked at each minute.
// Wait, walk and individual departures are marked without calling engine.options.
const oracleCache=new Map();
function oracle(place,time){
  const cacheKey=place+time;
  if(oracleCache.has(cacheKey))return oracleCache.get(cacheKey);
  const table=Array.from({length:P.close+1},()=>new Set()),result={};
  table[time].add(place);
  for(let t=time;t<=P.close;t++)for(const at of table[t]){
    if(result[at]===undefined)result[at]=t;
    if(t<P.close)table[t+1].add(at);
    for(const[to,n] of Object.entries(B.walks[at]))if(t+n<=P.close)table[t+n].add(to);
    for(const r of B.routes)if(r.from===at&&r.depart.includes(t)&&t+r.ride<=P.close)table[t+r.ride].add(r.to);
  }
  oracleCache.set(cacheKey,result);return result;
}
for(let j=0;j<queue.length;j++){
  const s=queue[j],opts=P.options(s),o=oracle(s.place,s.time),best=P.earliest(s.place,s.time);
  for(const k of Object.keys(B.places))assert.equal(best[k]<=P.close?best[k]:undefined,o[k]);
  assert.deepEqual(P.restore(P.archive(s)),s);replays++;
  if(s.done){
    terminal++;assert.equal(opts.length,0);assert(!s.mail.includes("open"));
    const e=P.ending(s);if(!endings.has(e.mask))endings.set(e.mask,{mask:e.mask,title:e.title,time:P.clock(s.time),mail:s.mail,log:s.log});
    outcomes.add(s.mail.join(","));continue;
  }
  active++;assert(opts.some(a=>a.id==="seal"));assert.equal(new Set(opts.map(a=>a.id)).size,opts.length);
  for(const a of opts){
    const before=JSON.stringify(s),n=P.act(s,a.id);edges++;assert.equal(before,JSON.stringify(s));
    assert(n.time>=s.time && n.time<=P.close);
    if(a.id==="seal"){assert(n.done);assert.equal(n.time,s.time);}else assert(n.time>s.time);
    if(a.type==="give"){
      const due=B.letters[a.i].due;assert(n.time<=due);
      if(n.time===due)tie++;
      assert.equal(n.mail[a.i],a.mode);
      assert(!P.options(n).some(x=>x.type==="give"));
    }
    if(a.type==="ride"){assert(a.depart>=s.time);if(s.log.length&&a.depart===s.time)transfers++;}
    if(s.time<60 && n.time>=60)midnight++;
    for(const [i,l] of B.letters.entries()){
      if(s.mail[i]!=="open")assert.equal(n.mail[i],s.mail[i]);
      if(n.time>l.due)assert.notEqual(n.mail[i],"open");
      if(n.mail[i]==="missed"&&s.mail[i]==="open")missed++;
    }
    if(["give","ride","walk","wait"].includes(a.type)){
      const dest=oracle(n.place,n.time),notes=P.forecast(s,a);
      for(const [i,l] of B.letters.entries()){
        const expect=s.mail[i]==="open"&&a.i!==i&&o[l.id]+2<=l.due&&!(dest[l.id]+2<=l.due);
        assert.equal(notes.includes("将错过"+B.places[l.id].name+"签收"),expect);
        checkedForecast++;
      }
    }
    if(!seen.has(key(n))){seen.add(key(n));queue.push(n);}
  }
}
assert.equal(endings.size,8);assert(tie&&midnight&&transfers&&missed);
const atQuay=P.replay(["ride-postquay"]),short=P.options(atQuay).find(a=>a.id==="give-fast"),long=P.options(atQuay).find(a=>a.id==="give-slow");
assert.deepEqual(P.forecast(atQuay,short),[]);
assert.deepEqual(P.forecast(atQuay,long),["将错过铅字房签收","赶不上 23:43 沿岸电车"]);
const sacrifice=P.replay(["ride-postquay","wait","wait","wait","wait"]);
assert(P.forecast(sacrifice,P.options(sacrifice).find(a=>a.id==="wait")).includes("将错过旧栈桥签收"));
const footAlternative=P.replay(["ride-postquay","give-fast","ride-quaypress","give-slow","walk-light","give-fast"]);
assert.equal(P.ending(footAlternative).mask,7);assert.equal(footAlternative.time,69);
const after=P.act(atQuay,long.id);
assert.equal(P.book.scene(after).title,"灯已挂回船头");
assert.match(B.scene(P.act(after,"ride-quaypress")).detail,/乡音/);
for(const raw of ["","null","{}",'{"format":"last-post/1","log":["give-fast"]}',P.archive({log:Array(60).fill("wait")})])assert.throws(()=>P.restore(raw));
assert.throws(()=>P.replay(["seal","wait"]));
assert.equal(P.clock(60),"00:00");
const samples=[...endings.values()].sort((a,b)=>a.mask-b.mask);
if(process.argv.includes("--write-examples")){
  fs.writeFileSync(path.join(__dirname,"../examples/endings.json"),JSON.stringify(samples,null,2)+"\n");
  fs.writeFileSync(path.join(__dirname,"../examples/full-shift.json"),P.archive({log:samples[7].log})+"\n");
}else assert.deepEqual(JSON.parse(fs.readFileSync(path.join(__dirname,"../examples/endings.json"))),samples);
console.log(JSON.stringify({reachableStates:seen.size,active,terminal,edges,roundTrips:replays,inclusiveHandoffs:tie,sameMinuteBoardings:transfers,midnightCrossings:midnight,newMisses:missed,oracleOrigins:oracleCache.size,forecastComparisons:checkedForecast,endings:endings.size,individualOutcomeCombinations:outcomes.size},null,2));
console.log("PASS all eight endings, immutable actions, inclusive windows, no nonterminal dead ends, every reachable state archived/replayed, independent minute-expanded route oracle, corrupt archives refused.");
