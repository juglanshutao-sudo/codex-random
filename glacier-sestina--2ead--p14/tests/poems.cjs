const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const p=require('../poem.js');
const printFiles=process.argv.includes('--readings');
const evidence=path.join(__dirname,'../evidence/v3/readings');
if(printFiles)fs.mkdirSync(evidence,{recursive:true});
const scheme=['碗槽铃绳姓灯','灯碗姓槽绳铃','铃灯绳碗槽姓','姓铃槽灯碗绳','绳姓碗铃灯槽','槽绳灯姓铃碗','姓铃碗'];
const endings=new Set();
let edges=0;
for(let n=0;n<8;n++){
  const code=n.toString(2).padStart(3,'0'),choices=p.fromCode(code);
  assert.equal(p.routeCode(choices),code);
  const chapters=p.titles.map((_,i)=>p.chapter(i,choices));
  assert.equal(chapters.flat().length,39);
  chapters.forEach((stanza,i)=>{
    assert.equal(stanza.map(line=>line.text.slice(-1)).join(''),scheme[i]);
    if(i<6)for(const line of stanza){
      const k=Math.floor(p.words.indexOf(line.word)/2);
      assert.equal(line.voice,k*2<i && choices[k]===line.word?'河流':'冰川');
    }
  });
  const tail=chapters[6].map(l=>l.text).join('\n');
  ['槽','绳','灯'].forEach((w,i)=>assert.ok(chapters[6][i].text.slice(0,-1).includes(w)));
  endings.add(tail);
  for(const role of ['冰川','河流']){
    const rows=p.score(choices,role);
    assert.deepEqual(rows.map(r=>r.no),Array.from({length:39},(_,i)=>i+1));
    for(const [k,r] of rows.entries()){
      assert.equal(r.speak,r.voice===role || k>=36);
      if(r.speak)assert.equal(r.body,chapters.flat()[k].text);
      else assert.ok(r.body.includes('「'+r.word+'」'));
      if(k && r.speak && r.voice!==rows[k-1].voice)assert.equal(r.cue,'接「'+rows[k-1].word+'」');
    }
  }
  for(let j=0;j<3;j++){
    if(code[j]==='1')continue;
    const other=[...choices];other[j]=p.pairs[j].words[1];
    for(let i=0;i<6;i++){
      const diff=chapters[i].filter((line,k)=>line.text!==p.chapter(i,other)[k].text).map(line=>line.word);
      assert.deepEqual(diff.sort(),i<=2*j?[]:[...p.pairs[j].words].sort());
    }
    edges++;
  }
  if(printFiles)fs.writeFileSync(path.join(evidence,code+'.txt'),p.script(choices)+'\n');
  console.log(code,choices.join(' → '),'39 lines',tail.split('\n')[2]);
}
assert.equal(endings.size,8);assert.equal(edges,12);
for(const bad of ['00','abc',null,101])assert.throws(()=>p.fromCode(bad));
for(const bad of [null,[],['碗','碗','姓']])assert.throws(()=>p.routeCode(bad));
for(const bad of [-1,7,0.5])assert.throws(()=>p.chapter(bad,[]));
assert.throws(()=>p.score(p.fromCode('000'),'合唱'));
console.log('16 role scores, handoff cues and silent listening; 8 distinct envois; 12 single-decision pairs; exact terminal scheme and 3 embedded words; invalid route + chapter inputs rejected.');
