const assert=require('node:assert/strict');
const films=require('../reels.js'), E=require('../engine.js');
// Independent author key indexes the three chosen draft/word pairs for each reel.
const key=[[[0,0],[1,1],[0,1]],[[1,0],[0,1],[1,0]],[[0,0],[1,1],[0,1]]];
const sources=[[1,2,0],[1,0,2],[2,0,1]];
films.forEach((film,f)=>{
  const chosen=key[f].map(([draft,word],i)=>({...E.blank(),draft,word,source:sources[f][i]}));
  assert.equal(E.review(film,chosen).result,'verified');
  let falseReadings=0;
  for(let i=0;i<3;i++)for(let draft=0;draft<2;draft++)for(let word=0;word<2;word++)for(let source=0;source<3;source++){
    const test=structuredClone(chosen); test[i]={...test[i],draft,word,source};
    const report=E.review(film,test);
    if(draft===key[f][i][0]&&word===key[f][i][1]&&source===sources[f][i])assert.equal(report.result,'verified');
    else {assert.equal(report.result,'conflict'); assert(report.rows[i].errors.every(err=>(err.frame===i||err.frame===i+1)&&err.doc===sources[f][i])); falseReadings++;}
  }
  const custom=structuredClone(chosen);
  custom[0]={...E.blank(),mode:'new',text:'隔岸 <回信> & 署名。'};
  assert.equal(E.review(film,custom).result,'rewrite');
  const seq=E.sequence(film,custom); assert.match(E.vtt(seq),/隔岸 &lt;回信&gt; &amp; 署名。\n〔修复者补写 · 再创作〕/);
  custom[1]=E.blank();assert.equal(E.review(film,custom).result,'incomplete');
  assert.deepEqual(E.sequence(film,chosen,true).map(x=>x.kind),['shot','missing','shot','missing','shot','missing','shot']);
  console.log(film.title+' | 3 attributed cards supported; '+falseReadings+' one-slot conflicts located; credited rewrite and incomplete paths confirmed.');
});
assert.equal(E.clean(films[0],[null,{source:999,draft:-1,word:true,mode:'oops'}])[1].source,null);
for(const [f,film] of films.entries()){
  const damaged=structuredClone(film);
  damaged.shots[0].facts=damaged.shots[0].facts.filter(x=>x!==damaged.gaps[0].before);
  const input=key[f].map(([draft,word],i)=>({...E.blank(),draft,word,source:sources[f][i]}));
  const result=E.review(damaged,input);
  assert.equal(result.result,'conflict'); assert.equal(result.rows[0].errors[0].frame,0);
}
console.log('Removing the opening condition from a preceding shot changes each apparently supported reading to a frame-specific conflict.');

for(const [f,film] of films.entries()){
  const selected=key[f].map(([draft,word],i)=>({...E.blank(),draft,word,source:sources[f][i]}));
  const numbered=selected.map((e,i)=>({...e,source:i}));
  assert.equal(E.review(film,numbered).result,'conflict');
  const i=1,g=film.gaps[i],archive=film.docs[g.source],prior=film.shots[i].facts;
  assert(g.drafts.every(d=>!film.shots[i+1].facts.includes(d.claim)));
  const row=archive.readings.find(r=>prior.includes(r[0])),other=archive.readings.find(r=>r!==row);
  for(const swapPrior of [false,true])for(const swapArchive of [false,true])for(const swapObject of [false,true]){
    const variant=structuredClone(film),after=variant.shots[i+1].facts,changed=variant.shots[i].facts;
    if(swapPrior)changed.splice(changed.indexOf(row[0]),1,other[0]);
    if(swapArchive){const [a,b]=variant.docs[g.source].readings;[a[3],b[3]]=[b[3],a[3]];}
    if(swapObject){const w=selected[i].word;after.splice(after.indexOf(g.words[w][1]),1,g.words[1-w][1]);}
    // Check the disputed card alone: altering a prior frame may also affect
    // its other neighbor's puzzle, which is outside this counterfactual.
    const valid=[];
    for(let draft=0;draft<2;draft++)for(let word=0;word<2;word++){
      const entries=structuredClone(selected);entries[i]={...entries[i],draft,word};
      if(!E.review(variant,entries).rows[i].errors.length)valid.push([draft,word]);
    }
    assert.deepEqual(valid,[[swapPrior!==swapArchive?1-selected[i].draft:selected[i].draft,swapObject?1-selected[i].word:selected[i].word]]);
  }
  const old=selected.map((e,i)=>({...e,source:i})),migrated=E.migrateLegacy(film,old);
  assert.deepEqual(migrated.map(e=>e.source),sources[f]);assert.equal(migrated[1].draft,null);
  assert.equal(migrated[1].legacy,g.legacyLines[old[1].draft].replace('{w}',g.words[old[1].word][0]));
  console.log(film.title+' | numbered-source shortcut rejected; same following shot has two plausible readings until the preceding cue is joined to its archival table. Eight cue/document/following-object permutations each have one reading; V1 citation identity and superseded wording preserved.');
}
