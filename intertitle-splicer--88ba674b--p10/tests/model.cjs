const assert=require('node:assert/strict');
const films=require('../reels.js'), E=require('../engine.js');
// Independent author key indexes the three chosen draft/word pairs for each reel.
const key=[[[0,0],[1,1],[0,1]],[[1,0],[0,1],[1,0]],[[0,0],[1,1],[0,1]]];
films.forEach((film,f)=>{
  const chosen=key[f].map(([draft,word],i)=>({...E.blank(),draft,word,source:i}));
  assert.equal(E.review(film,chosen).result,'verified');
  let falseReadings=0;
  for(let i=0;i<3;i++)for(let draft=0;draft<2;draft++)for(let word=0;word<2;word++)for(let source=0;source<3;source++){
    const test=structuredClone(chosen); test[i]={...test[i],draft,word,source};
    const report=E.review(film,test);
    if(draft===key[f][i][0]&&word===key[f][i][1]&&source===i)assert.equal(report.result,'verified');
    else {assert.equal(report.result,'conflict'); assert(report.rows[i].errors.every(err=>err.frame===i+1&&err.doc===i)); falseReadings++;}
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
  const input=key[f].map(([draft,word],source)=>({...E.blank(),draft,word,source}));
  const result=E.review(damaged,input);
  assert.equal(result.result,'conflict'); assert.equal(result.rows[0].errors[0].frame,0);
}
console.log('Removing the opening condition from a preceding shot changes each apparently supported reading to a frame-specific conflict.');
