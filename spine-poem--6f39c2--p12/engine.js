"use strict";
const Spine = (() => {
  const lower = s => s.replace(/[A-Z]/g, c => c.toLowerCase());
  const banned = (s, a, b, rule) => s.includes(b) || (rule === 100 && s.includes(a));

  function prepare(source, input) {
    if (typeof source !== "string" || source.length > 24000) throw Error("Use up to 24,000 source characters.");
    if (typeof input !== "string" || !/^[a-zA-Z\s]+$/.test(input)) throw Error("Use A–Z letters and spaces for the spine.");
    const name = input.replace(/\s/g, "").toUpperCase();
    if (!name.length || name.length > 32) throw Error("Choose a spine of 1–32 letters.");
    const words = [];
    const re = /\p{L}[\p{L}\p{M}]*(?:['’\-][\p{L}\p{M}]+)*/gu;
    for (const match of source.matchAll(re)) {
      const raw = match[0];
      if (raw.length > 64) throw Error("One source word exceeds the 64-character limit.");
      words.push({raw, text:lower(raw), start:match.index, end:match.index+raw.length});
    }
    if (!words.length) throw Error("Enter source text containing words.");
    return {source, name, words};
  }

  // A candidate's prefix depends only on itself. Keep the earliest earlier
  // reachable anchor with a legal suffix while advancing through source words.
  function route(words, name, rule, {pin=null, frontier=false, reverse=false}={}) {
    // In reverse order the 50% rule still excludes the original next letter.
    const blocked=(text,prior,here)=>reverse ? banned(text,here,prior,rule) : banned(text,prior,here,rule);
    let previous = [];
    for (let layer=0; layer<name.length; layer++) {
      const next = [], letter = name[layer], preceding = name[layer-1];
      let seek=0, predecessor=null;
      for (let i=0; i<words.length; i++) {
        while (seek<previous.length && previous[seek].i < i) {
          const p=previous[seek++];
          if (!predecessor && !blocked(words[p.i].text.slice(p.j+1), preceding, letter)) predecessor=p;
        }
        if (layer && !predecessor) continue;
        const word=words[i].text;
        for (let j=word.indexOf(letter); j!==-1; j=word.indexOf(letter,j+1)) {
          if (pin && layer===pin.line-1 && (i!==pin.word-1 || j!==pin.character-1)) continue;
          if (!layer || !blocked(word.slice(0,j), preceding, letter)) {
            next.push({i,j,prev:predecessor});
          }
        }
      }
      if (!next.length) return {failedAt:layer, letter:letter.toUpperCase()};
      previous=next;
    }
    if (frontier) return {states:previous};
    const path=[];
    for (let p=previous[0];p;p=p.prev) path.push({i:p.i,j:p.j});
    return {path:path.reverse()};
  }

  // Anchor words are mandatory. Add only contiguous, legal, unclaimed
  // neighbours. Give the first half of the gap to the earlier line.
  function arrange(words, path, rule, wings) {
    return path.map(({i,j},k) => {
      const prior=path[k-1], after=path[k+1], here=words[i].text[j];
      const leftStop=prior ? Math.floor((prior.i+i)/2)+1 : 0;
      const rightStop=after ? Math.floor((i+after.i)/2) : words.length-1;
      let left=i, right=i;
      while(left>leftStop && i-left<wings) {
        if(prior && banned(words[left-1].text, words[prior.i].text[prior.j],here,rule)) break;
        left--;
      }
      while(right<rightStop && right-i<wings) {
        if(after && banned(words[right+1].text,here,words[after.i].text[after.j],rule)) break;
        right++;
      }
      const before=words.slice(left,i).map(w=>w.text+" ").join("")+words[i].text.slice(0,j);
      const tail=words[i].text.slice(j+1)+words.slice(i+1,right+1).map(w=>" "+w.text).join("");
      return {before,mark:here.toUpperCase(),after:tail,word:i+1,offset:j,
        first:left+1,last:right+1,start:words[left].start,end:words[right].end,
        markAt:words[i].start+j};
    });
  }

  function choices(input,rule,line) {
    if (![50,100].includes(rule) || !Number.isInteger(line) || line<1 || line>input.name.length) throw Error("Invalid rule or line.");
    const name=lower(input.name), rev=s=>s.split("").reverse().join("");
    const forward=route(input.words,name.slice(0,line),rule,{frontier:true}).states || [];
    const backwards=input.words.map(w=>({text:rev(w.text)})).reverse();
    const reverse=route(backwards,rev(name.slice(line-1)),rule,{frontier:true,reverse:true}).states || [];
    const possible=new Set(reverse.map(p=>{
      const w=input.words[input.words.length-1-p.i];
      return w.start+w.text.length-1-p.j;
    }));
    return forward.filter(p=>possible.has(input.words[p.i].start+p.j))
      .map(p=>({line,word:p.i+1,character:p.j+1}));
  }

  function compose(input, rule=100, wings=1, pin=null) {
    if (![50,100].includes(rule)) throw Error("The rule must be 50 or 100.");
    if (![0,1,2].includes(wings)) throw Error("Use 0, 1 or 2 wing words per side.");
    if(pin){
      const {line,word,character}=pin;
      if(![line,word,character].every(Number.isInteger) ||
        line<1 || line>input.name.length || word<1 || word>input.words.length ||
        character<1 || input.words[word-1].text[character-1]!==lower(input.name[line-1])){
        throw Error("The anchor must identify the required spine letter at a real source word and character.");
      }
    }
    const result=route(input.words,lower(input.name),rule,{pin});
    if (!result.path) return {rule,name:input.name,...result,...(pin?{pin}:{})};
    const lines=arrange(input.words,result.path,rule,wings);
    return {rule,name:input.name,lines,...(pin?{pin}:{})};
  }

  function plain(poem) {
    if (!poem.lines) return failure(poem);
    const column=Math.max(...poem.lines.map(l=>Array.from(l.before).length));
    return poem.lines.map(l=>" ".repeat(column-Array.from(l.before).length)+l.before+l.mark+l.after).join("\n");
  }

  function failure(poem) {
    return (poem.pin?"With the selected anchor: ":"")+"No path to "+poem.letter+" at line "+(poem.failedAt+1)+" of "+poem.name.length+".";
  }
  return {prepare, compose, choices, plain, failure};
})();
if (typeof module !== "undefined" && module.exports) module.exports=Spine;
