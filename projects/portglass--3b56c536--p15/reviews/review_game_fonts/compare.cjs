const path = require('node:path'), fs=require('node:fs'), assert=require('node:assert/strict');
const crypto=require('node:crypto'), engine=require(path.join(process.cwd(),'optics')), levels=require(path.join(process.cwd(),'levels'));
const expected=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
for(const [id,e] of expected.entries()) {
  const m=engine.compile(levels[id]), byLayout=new Map(m.candidates.map(x=>[x.layout,x]));
  const ordered=e.layouts.map(x=>byLayout.get(x)); assert.equal(ordered.length,m.candidates.length);
  assert.deepEqual(ordered.map(x=>x.sig),e.sigs);
  const digest=crypto.createHash('sha256');
  const bits=ordered.map((_,i)=>1n<<BigInt(i));
  for (const key of e.states) {
    const mask=BigInt(key), live=ordered.filter((_,i)=>Boolean(bits[i]&mask));
    const ranking=engine.rankings(live).map(x=>[x.port,x.worst,x.buckets]);
    digest.update(JSON.stringify([key,ranking])+'\n');
  }
  assert.equal(digest.digest('hex'),e.ranking_hash);
  for(const answer of e.solutions) {
    const state=engine.start(levels[id]);
    for(const move of e.play){
      const r=engine.probe(state,move.port); assert.equal(r.exit,move.exit);
      assert.equal(state.survivors.length,move.count); assert(engine.probe(state,move.exit).repeated);
    }
    assert.equal(engine.guess(state,e.alt).kind,'conflict');
    assert.equal(engine.guess(state,answer).kind,id===3?'equivalent':'exact');
    if(id===3){
      state.model.mode='exact';assert.equal(engine.guess(state,answer).kind,'ambiguous');
    }
  }
  console.log(levels[id].name + ': all maps, every reachable hint ranking and all accepted orientations match');
}
