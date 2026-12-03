'use strict';
const Splicer = (() => {
  const blank = () => ({mode:'archive', draft:null, word:null, source:null, text:''});
  const validIndex = (n,list) => Number.isInteger(n) && n>=0 && n<list.length;
  function clean(film, entries) {
    return film.gaps.map((gap,i) => {
      const raw=Array.isArray(entries) && entries[i] || {};
      return {...(typeof raw.legacy==='string'?{legacy:raw.legacy.slice(0,160)}:{}),mode:raw.mode==='new'?'new':'archive',draft:validIndex(raw.draft,gap.drafts)?raw.draft:null,
        word:validIndex(raw.word,gap.words)?raw.word:null,source:validIndex(raw.source,film.docs)?raw.source:null,
        text:typeof raw.text==='string'?Array.from(raw.text.trim()).slice(0,64).join(''):''};
    });
  }
  function migrateLegacy(film,raw) {
    const entries=clean(film,raw);
    entries.forEach((e,i)=>{
      if(e.source!==null)e.source=film.docs.findIndex(d=>d.legacyIndex===e.source);
      const old=film.gaps[i].legacyLines;
      if(old&&e.draft!==null){
        e.legacy=old[e.draft].replace('{w}',film.gaps[i].words[e.word]?.[0]||'〔缺字〕');
        e.draft=null;
      }
    });
    return entries;
  }
  function card(film,i,e) {
    if(e.mode==='new') return e.text.trim()?{text:e.text.trim().replace(/\s+/gu,' '),credit:'修复者补写 · 再创作',kind:'new'}:null;
    const g=film.gaps[i];
    if(!validIndex(e.draft,g.drafts)||!validIndex(e.word,g.words)||!validIndex(e.source,film.docs)) return null;
    return {text:g.drafts[e.draft].line.replace('{w}',g.words[e.word][0]),credit:'引据 · '+film.docs[e.source].title,kind:'archive'};
  }
  function review(film,entries) {
    const rows=film.gaps.map((gap,i)=>{
      const e=entries[i], value=card(film,i,e), errors=[];
      if(!value) return {value:null,errors:[]};
      if(e.mode==='archive'){
        if(!gap.crossRead&&!film.shots[i].facts.includes(gap.before))
          errors.push({type:'前镜条件',frame:i,doc:gap.source,detail:film.shots[i].description});
        const claims=[gap.drafts[e.draft].claim,gap.words[e.word][1]];
        claims.forEach((claim,k)=>{
          if(gap.crossRead&&k===0){
            const prior=film.shots[i],document=film.docs[gap.source];
            const row=document.readings.find(r=>prior.facts.includes(r[0]));
            if(!row||row[3]!==claim)errors.push({type:'前镜与档案合读',frame:i,doc:gap.source,
              detail:row?'镜中可见「'+row[1]+'」，原页此栏记「'+row[2]+'」。':'此前镜缺少档案表中可辨识的记号。'});
            return;
          }
          const frame=gap.proofs[k], shot=film.shots[frame];
          if(!shot.facts.includes(claim)) errors.push({type:k===0?'卡式文意':'缺字读法',frame,doc:gap.source,detail:shot.description});
        });
        if(e.source!==gap.source) errors.push({type:'引据出处',frame:gap.proofs[0],doc:gap.source,detail:'所引档案无法支持这句底稿。'+film.docs[gap.source].body});
      }
      return {value,errors};
    });
    const result=rows.some(r=>!r.value)?'incomplete':rows.some(r=>r.errors.length)?'conflict':rows.some(r=>r.value.kind==='new')?'rewrite':'verified';
    return {result,rows};
  }
  function sequence(film,entries,raw=false) {
    const seq=[];
    for(let i=0;i<4;i++){
      seq.push({kind:'shot',shot:i,title:film.shots[i].title,ms:4000});
      if(i<3){
        const value=!raw&&card(film,i,entries[i]);
        const item=value||{text:'此处字幕卡佚失',credit:'缺口 '+(i+1),kind:'missing'};
        seq.push({...item,slot:i,ms:Math.max(4000,Math.ceil(Array.from(item.text).length/5)*1000)});
      }
    }
    return seq;
  }
  function vtt(sequence) {
    const time=ms=>new Date(ms).toISOString().slice(11,23);
    let offset=0,rows=['WEBVTT',''];
    for(const f of sequence){
      if(f.kind!=='shot'){
        const escaped=f.text.replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;');
        rows.push('card-'+(f.slot+1),time(offset)+' --> '+time(offset+f.ms),escaped,'〔'+f.credit+'〕','');
      }
      offset+=f.ms;
    }
    return rows.join('\n')+'\n';
  }
  return {blank,clean,migrateLegacy,card,review,sequence,vtt};
})();
if(typeof module!=='undefined') module.exports=Splicer;
