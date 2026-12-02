/* Pure campaign rules. A save is only a seed and a validated sequence of decisions. */
(function (root) {
  const works = [
    ['evening-estuary','Evening Estuary','Place'],['night-tide','Night Tide','Place'],
    ['south-arcade','South Arcade','Place'],['pool-arcade','Poolside Arcade','Place'],
    ['indigo-herbarium','Indigo Herbarium','Flora'],['olive-branch','Olive Branch','Flora'],
    ['marigold-study','Marigold Study','Flora'],['night-garden','Night Garden','Flora'],
    ['black-figure','Black-Figure Urn','Form'],['blue-flask','Blue Flask','Form'],
    ['earth-bowl','Earthen Bowl','Form'],['folded-orbit','Folded Orbit','Form']
  ].map(([art,title,family]) => ({art,title,family}));
  const families=['Flora','Form','Place'];
  const months=['January','February','March','April','May','June','July','August','September','October','November','December'];
  const edges=[[0,1],[1,2],[3,4],[4,5],[0,3],[1,4],[2,5]];
  const keys=['A1','A2','A3','B1','B2','B3'];
  const maxTurns=12;
  function rng(seed) {
    let state=seed>>>0;
    return () => { state=(Math.imul(state,1664525)+1013904223)>>>0; return state/4294967296; };
  }
  function initial(seed=1847) {
    if (!Number.isInteger(seed)||seed<0||seed>999999) throw Error('Invalid edition number');
    const wall=Array(6).fill(null);
    wall[0]={work:0,base:2,due:3};
    wall[4]={work:4,base:1,due:4};
    return {seed,turn:1,total:0,wall,history:[]};
  }
  function focus(s) {return [...families,'Ensemble'][Math.min(3,Math.floor((s.turn-1)/3))];}
  function offers(s) {
    if(s.turn>maxTurns) return [];
    const active=new Set(s.wall.filter(Boolean).map(x=>x.work));
    const draw=rng(s.seed+Math.imul(s.turn,2654435761));
    const menu=[];
    for(const family of families) {
      const pool=works.map((w,i)=>w.family===family&&!active.has(i)?i:null).filter(i=>i!==null);
      const index=Math.floor(draw()*pool.length),roll=Math.floor(draw()*5);
      const length=[2,3,5,6,8][roll];
      if(pool.length) menu.push({work:pool[index],base:[3,3,2,2,1][roll],due:s.turn+length-1});
    }
    return menu;
  }
  function tally(s,wall) {
    const hung=wall.filter(Boolean),kinds=hung.map(x=>works[x.work].family);
    const pairs=edges.filter(([a,b])=>wall[a]&&wall[b]&&works[wall[a].work].family===works[wall[b].work].family);
    const theme=focus(s);
    const bonus=theme==='Ensemble'?(new Set(kinds).size===3?6:0):2*kinds.filter(k=>k===theme).length;
    return {works:hung.reduce((v,x)=>v+x.base,0),pairs:pairs.length*3,focus:bonus,links:pairs};
  }
  function project(s,choice,at){
    if(s.turn>maxTurns) throw Error('Season has ended');
    let wall=s.wall.slice(),fee=0,early=null;
    if(choice!==null){
      const menu=offers(s);
      if(!Number.isInteger(choice)||!menu[choice]||!Number.isInteger(at)||at<0||at>=6)throw Error('Invalid placement');
      early=wall[at];
      if(early) fee=2;
      wall[at]=menu[choice];
    }else if(at!==null)throw Error('Invalid pass');
    const points=tally(s,wall);
    return {wall,early,fee,points,gain:points.works+points.pairs+points.focus-fee};
  }
  function close(s,choice,at) {
    const p=project(s,choice,at);
    const returned=[];
    if(p.early) returned.push({work:p.early.work,at,reason:'Early',due:p.early.due});
    const wall=p.wall.map((loan,slot)=>{
      if(loan && (loan.due===s.turn || s.turn===maxTurns)) {
        returned.push({work:loan.work,at:slot,reason:loan.due===s.turn?'On time':'Season close',due:loan.due});
        return null;
      }
      return loan;
    });
    const event={turn:s.turn,choice,at,gain:p.gain,points:p.points,fee:p.fee,shown:p.wall,returned,total:s.total+p.gain,work:choice===null?null:p.wall[at].work};
    return {...s,turn:s.turn+1,total:event.total,wall,history:[...s.history,event]};
  }
  // Compare two possible openings. In each branch future months keep the surviving hang.
  function compareHang(s,choice,at){
    if(choice===null)throw Error('Choose a loan to compare');
    let keep=s,draft=s;
    const rows=[];
    while(keep.turn<=maxTurns && rows.length<3){
      const first=rows.length===0;
      keep=close(keep,null,null);
      draft=close(draft,first?choice:null,first?at:null);
      const standing=keep.history.at(-1),proposed=draft.history.at(-1);
      rows.push({turn:standing.turn,keep:standing,draft:proposed,delta:proposed.gain-standing.gain});
    }
    if(!rows.length)throw Error('Season has ended');
    return {rows,keep:keep.total-s.total,draft:draft.total-s.total,delta:draft.total-keep.total};
  }
  function pack(s){return {v:1,seed:s.seed,moves:s.history.map(h=>[h.choice,h.at])};}
  function restore(data){
    if(!data || !Number.isInteger(data.seed) || data.v!==1||!Array.isArray(data.moves)||data.moves.length>maxTurns)throw Error('Invalid season record');
    let s=initial(data.seed);
    for(const move of data.moves){
      if(!Array.isArray(move)||move.length!==2)throw Error('Invalid decision');
      s=close(s,...move);
    }
    return s;
  }
  const api={works,families,months,edges,keys,maxTurns,initial,focus,offers,tally,project,close,compareHang,pack,restore};
  if(typeof module!=='undefined'&&module.exports)module.exports=api;
  root.Loans=api;
})(globalThis);
