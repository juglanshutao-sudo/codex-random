// A node is one lane just before a crossing. The last row wraps to the first.
export function braid(strands, word) {
  if (!Number.isInteger(strands) || strands < 2 || !word.length ||
      word.some(g => !Number.isInteger(g) || !g || Math.abs(g) >= strands)) {
    throw new Error('Invalid signed braid word');
  }
  const size = strands * word.length;
  const parents = Array.from({length:size}, (_, i) => i);
  function find(x) {
    while (parents[x] !== x) x = parents[x] = parents[parents[x]];
    return x;
  }
  const node = (row, lane) => (row % word.length) * strands + lane;
  const segments = [], crossings = [];
  word.forEach((g,row) => {
    const left = Math.abs(g)-1, over = g>0 ? left : left+1;
    const under = g>0 ? left+1 : left;
    const to = lane => lane===left ? left+1 : lane===left+1 ? left : lane;
    for(let lane=0; lane<strands; lane++) {
      const a=node(row,lane), b=node(row+1,to(lane));
      if(lane!==under) parents[find(a)]=find(b);
      segments.push({row,lane,to:to(lane),a,b,kind:lane===under?'under':lane===over?'over':'plain'});
    }
    crossings.push([node(row,over),node(row,under),node(row+1,to(under))]);
  });
  const roots=[...new Set(Array.from({length:size},(_,i)=>find(i)))];
  const arc=x=>roots.indexOf(find(x));
  return {strands,word,count:roots.length,
    segments:segments.map(s=>({...s,a:arc(s.a),b:arc(s.b)})),
    crossings:crossings.map(c=>c.map(arc))};
}

export const letter=i=>String.fromCharCode(65+i);
export const names=['Madder','Indigo','Ochre'];
export const symbols=['●','◆','▲'];
export const colours=['#ad4535','#326b81','#997016'];
export function allowed(clues,i,c) {
  return clues.every(q=>q.arc!==i || (q.kind==='is' ? q.colour===c : q.colour!==c));
}
export function empty(model, clues) {
  return Array.from({length:model.count},(_,i)=>clues.find(q=>q.arc===i && q.kind==='is')?.colour??-1);
}
export function audit(model,clues,values) {
  const status = model.crossings.map(c=>{
    const a=c.map(i=>values[i]);
    if (a.includes(-1)) return 'open';
    return (a[0]+a[1]+a[2])%3===0?'valid':'clash';
  });
  const forbidden=values.flatMap((c,i)=>c>=0 && !allowed(clues,i,c)?[i]:[]);
  const complete=!values.includes(-1), fullPalette=new Set(values).size===3;
  return {status,forbidden,complete,won:complete && fullPalette && !forbidden.length && !status.includes('clash')};
}
// Enumerate permitted 3-colour patterns per crossing, propagate domains, then
// branch on the smallest residual domain. Repeated arc IDs must agree.
const patterns=[[0,0,0],[1,1,1],[2,2,2],[0,1,2],[0,2,1],[1,0,2],[1,2,0],[2,0,1],[2,1,0]];
export function solve(model,clues=[],values=Array(model.count).fill(-1),nontrivial=true,limit=Infinity) {
  const initial=values.map((v,i)=>[0,1,2].filter(c=>(v<0 || c===v) && allowed(clues,i,c)));
  const solutions=[];
  function visit(dom) {
    if(solutions.length>=limit || dom.some(d=>!d.length)) return;
    let changed=true;
    while(changed) {
      changed=false;
      for(const cross of model.crossings) {
        const ok=patterns.filter(p=>cross.every((id,k)=>dom[id].includes(p[k]) &&
          cross.every((other,j)=>other!==id || p[k]===p[j])));
        if(!ok.length) return;
        cross.forEach((id,k)=>{
          const next=dom[id].filter(c=>ok.some(p=>p[k]===c));
          if(next.length<dom[id].length) {dom[id]=next;changed=true;}
        });
      }
    }
    let choice=-1;
    dom.forEach((d,i)=>{if(d.length>1 && (choice<0 || d.length<dom[choice].length)) choice=i;});
    if(choice<0) {
      const answer=dom.map(d=>d[0]);
      if(!nontrivial || new Set(answer).size===3) solutions.push(answer);
      return;
    }
    for(const c of dom[choice]) {const next=dom.slice(); next[choice]=[c]; visit(next);}
  }
  visit(initial); return solutions;
}

export function nextHint(model,clues,values) {
  const note=message=>({arc:-1,message});
  const result=audit(model,clues,values);
  if(result.won) return note('All crossings agree. This plate is complete.');
  if(result.forbidden.length) return note('Arc '+letter(result.forbidden[0])+' conflicts with a printed clue. Revisit its dye.');
  const bad=result.status.indexOf('clash');
  if(bad>=0) return note('At crossing '+(bad+1)+', two arcs agree and the third differs. Trace the three letters again.');
  const full=solve(model,clues,values);
  if(!full.length) {
    for(let i=0;i<values.length;i++) {
      if(values[i]<0 || clues.some(q=>q.kind==='is' && q.arc===i)) continue;
      const trial=values.slice();trial[i]=-1;
      if(solve(model,clues,trial,true,1).length) return note('The current dyes leave no completion. Try clearing arc '+letter(i)+'.');
    }
    return note('These dyes leave no completion. Undo recent moves and check the clues.');
  }
  const forced=i=>values[i]<0 && full.every(answer=>answer[i]===full[0][i]);
  for(const [j,c] of model.crossings.entries()) {
    const gaps=[...new Set(c.filter(i=>values[i]<0))];
    if(gaps.length===1 && forced(gaps[0])) {
      return {arc:gaps[0],message:'At crossing '+(j+1)+', compare '+c.map(letter).join(' · ')+'. Only '+letter(gaps[0])+' still needs dye.'};
    }
  }
  const arc=values.findIndex((_,i)=>forced(i));
  if(arc>=0) return {arc,message:'Try arc '+letter(arc)+'. Test its three possible dyes against the clues and the crossing rules.'};
  return note(full.length+' completions remain. Try a dye and follow its arc.');
}

export function hint(model,clues,values) {
  return nextHint(model,clues,values).message;
}

export function dyeProof(model,clues,values,arc) {
  if(arc<0 || values[arc]!==-1) return [];
  const facts=[
    ...clues.map(q=>({kind:'clue',q})),
    ...values.flatMap((colour,i)=>colour<0 || clues.some(q=>q.kind==='is' && q.arc===i && q.colour===colour)
      ? []:[{kind:'placed',q:{kind:'is',arc:i,colour}}]),
    ...model.crossings.map((_,j)=>({kind:'crossing',j})),
    {kind:'palette'}
  ];
  function possible(facts,colour) {
    const part={count:model.count,crossings:facts.filter(f=>f.kind==='crossing').map(f=>model.crossings[f.j])};
    const evidence=facts.filter(f=>f.q).map(f=>f.q);
    evidence.push({arc,colour,kind:'is'});
    return solve(part,evidence,undefined,facts.some(f=>f.kind==='palette'),1).length>0;
  }
  return [0,1,2].map(colour=>{
    if(possible(facts,colour)) return {colour,possible:true,facts:[]};
    // Delete one premise whenever the hypothesis remains impossible. The result
    // is irredundant for this hypothesis, though not necessarily shortest.
    let core=facts;
    for(let j=facts.length-1;j>=0;j--){
      const smaller=core.filter(f=>f!==facts[j]);
      if(!possible(smaller,colour)) core=smaller;
    }
    return {colour,possible:false,facts:core};
  });
}

export function describeFact(f,model) {
  if(f.kind==='palette') return 'The finished knot uses all three dyes.';
  if(f.kind==='crossing') return 'Crossing '+(f.j+1)+' ('+model.crossings[f.j].map(letter).join(' · ')+') takes one dye or all three.';
  const q=f.q;
  if(f.kind==='placed') return 'You dyed '+letter(q.arc)+' '+names[q.colour]+'.';
  return 'The printed clue '+(q.kind==='is'?'fixes '+letter(q.arc)+' to ':'excludes ')+names[q.colour]+
    (q.kind==='is'?'.':' for '+letter(q.arc)+'.');
}
