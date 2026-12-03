/* Shared by the static browser app and the Node checks. */
(() => {
  'use strict';
  const graphemes = new Intl.Segmenter(undefined, {granularity:'grapheme'});
  const punct = /^\p{P}*$/u;
  const requireValue = (test, message) => { if (!test) throw Error(message); };
  function tokenize(source, mode) {
    requireValue(typeof source === 'string' && source.length <= 24000, 'Use a source of at most 24,000 characters.');
    requireValue(['words','marks'].includes(mode), 'Choose a boundary mode.');
    const marked = source.replace(/\r\n?/g, '\n');
    const clean = mode === 'marks' ? marked.replaceAll('|','') : marked;
    const boundaries = new Set([...graphemes.segment(clean)].map(g => g.index).concat(clean.length));
    const tokens = [];
    let offset = 0;
    marked.split('\n').forEach((line, lineIndex) => {
      let column = 0;
      let word = 0;
      const add = (raw, start) => {
        requireValue(boundaries.has(start) && boundaries.has(start + raw.length), 'A divider cuts a character. Move it outside the accent or emoji.');
        const trailing = raw.match(/\p{P}+$/u)?.[0] || '';
        const stem = raw.slice(0,raw.length-trailing.length);
        requireValue(stem.length > 0, 'Attach free-standing punctuation to a word using the | divider mode.');
        tokens.push({raw, stem, trailing, start, end:start+raw.length, line:lineIndex+1, word:++word});
      };
      if (mode === 'marks') {
        line.split('|').forEach((unit, index, units) => {
          const trimmed = unit.trim();
          requireValue(trimmed || units.length === 1, 'Put a word on both sides of each | divider.');
          if (index) requireValue(boundaries.has(offset+column), 'A divider cuts a character. Move it outside the accent or emoji.');
          if (trimmed) add(trimmed, offset+column+unit.indexOf(trimmed));
          column += unit.length;
        });
      } else {
        for (const hit of line.matchAll(/\S+/gu)) add(hit[0],offset+hit.index);
        column = line.length;
      }
      offset += column+1;
    });
    requireValue(tokens.length > 0 && tokens.length <= 160, 'Use between 1 and 160 terminal words.');
    return {clean,tokens};
  }
  function extract(parsed, rows) {
    let cursor = 0, result = '';
    parsed.tokens.forEach((t,i) => {
      result += parsed.clean.slice(cursor,t.start) + rows[i].anchor;
      cursor=t.end;
    });
    return result + parsed.clean.slice(cursor);
  }
  function create(source,mode='words',title='Untitled poem',credit='') {
    const parsed = tokenize(source,mode);
    return {format:'last-words/1',title,credit,source,mode,rows:parsed.tokens.map(t=>({
      anchor:t.raw,body:'',tail:t.trailing,join:/[\p{Script=Han}\p{Script=Hiragana}\p{Script=Katakana}]/u.test(t.stem)?'':' ',before:false
    }))};
  }
  function validate(d) {
    requireValue(d && d.format === 'last-words/1', 'This file is not a Last Words draft.');
    requireValue([d.title,d.credit].every(x=>typeof x==='string' && x.length<=300 && !/[\r\n]/.test(x)), 'Invalid title or credit.');
    const parsed=tokenize(d.source,d.mode);
    requireValue(Array.isArray(d.rows) && d.rows.length===parsed.tokens.length,'Line count differs from the source.');
    d.rows.forEach((r,i)=>{
      requireValue(r && r.anchor===parsed.tokens[i].raw,'A saved ending differs from the source.');
      requireValue(typeof r.body==='string' && r.body.length<=1500 && !/[\r\n]/.test(r.body),'Invalid line body.');
      requireValue(typeof r.tail==='string' && r.tail.length<=24 && punct.test(r.tail),'Use punctuation only after the fixed ending.');
      requireValue(['',' '].includes(r.join) && typeof r.before==='boolean' && (i>0 || !r.before),'Invalid spacing or stanza.');
    });
    return parsed;
  }
  function readings(d) {
    const p=validate(d);
    const surface=d.rows.map((r,i)=>(r.before?'\n':'') + (r.body?r.body+r.join:'') + p.tokens[i].stem+r.tail).join('\n');
    return {surface,terminal:extract(p,d.rows)};
  }
  function transpose(d,a,b) {
    requireValue([a,b].every(i=>Number.isInteger(i)&&i>=0&&i<d.rows.length),'Choose two existing lines.');
    const first=d.rows[a], second=d.rows[b];
    [first.body,second.body]=[second.body,first.body];
  }
  // Preserve a maximum-length sequence of equal end words. When a repeated
  // word admits multiple alignments, prefer the earliest still-available pair.
  function revise(old, next, mode='anchors', placements=null) {
    validate(old); validate(next);
    requireValue(['anchors','lines','manual'].includes(mode), 'Unknown revision mode.');
    const a=old.rows, b=next.rows, pairs=[];
    if(mode==='manual'){
      requireValue(Array.isArray(placements) && placements.length===b.length,'Every new line needs a placement.');
      const taken=new Set();
      for(let j=0;j<b.length;j++){
        const i=placements[j];
        if(i===null)continue;
        requireValue(Number.isInteger(i) && i>=0 && i<a.length,'Invalid original line.');
        requireValue(!taken.has(i),'An original opening can be placed once.');
        taken.add(i);pairs.push([i,j]);
      }
    }else if(mode==='lines'){
      for(let i=0;i<Math.min(a.length,b.length);i++)pairs.push([i,i]);
    }else{
      const remaining=Array.from({length:a.length+1},()=>new Uint16Array(b.length+1));
      for(let i=a.length-1;i>=0;i--)for(let j=b.length-1;j>=0;j--){
        remaining[i][j]=a[i].anchor===b[j].anchor
          ?1+remaining[i+1][j+1]:Math.max(remaining[i+1][j],remaining[i][j+1]);
      }
      for(let i=0,j=0;i<a.length && j<b.length;){
        if(a[i].anchor===b[j].anchor)pairs.push([i++,j++]);
        else if(remaining[i][j+1]>=remaining[i+1][j])j++;
        else i++;
      }
    }
    const used=new Set(), oldForNew=b.map(()=>null);
    for(const [i,j] of pairs){
      used.add(i);oldForNew[j]=i;
      Object.assign(b[j],{body:a[i].body,before:j>0 && a[i].before});
      if(a[i].anchor===b[j].anchor)Object.assign(b[j],{tail:a[i].tail,join:a[i].join});
    }
    validate(next);
    return {draft:next,oldForNew,matched:pairs.length,added:b.length-pairs.length,
      unused:a.map((row,i)=>({line:i+1,anchor:row.anchor,body:row.body})).filter(x=>!used.has(x.line-1))};
  }
  const api={tokenize,extract,create,validate,readings,transpose,revise};
  if(typeof module!=='undefined') module.exports=api;
  else window.Galley=api;
})();
