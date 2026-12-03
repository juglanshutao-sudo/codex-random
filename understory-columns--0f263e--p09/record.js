const Ledger=(()=>{
  const R=typeof Rules==='undefined'?require('./engine.js'):Rules;
  function segment(before,from,to,actor,turn,part,length){
    const jump=Math.abs(from%5-to%5)===2,over=jump?(from+to)/2:null;
    const b=R.step(before,from,to);
    const changed=jump && !!b[over] && before[over][0]!==b[over][0];
    const text=R.coord(from)+(jump?' × ':' → ')+R.coord(to)+(jump?' · '+R.coord(over)+(changed?' 易主':' 取顶'):'');
    return {b,before,s:part===length?R.other(actor):actor,actor,text,turn,from,to,over,changed,part,length};
  }
  function state(start,first,moves){
    let b=start,s=first;
    const seen=new Map([[R.key(b,s),1]]);
    const frames=[{b,s,text:'开局',turn:0}];
    moves.forEach((path,i)=>{
      for(let j=1;j<path.length;j++){
        const frame=segment(b,path[j-1],path[j],s,i+1,j,path.length-1);
        frames.push(frame);b=frame.b;
      }
      s=R.other(s);
      const k=R.key(b,s);seen.set(k,(seen.get(k)||0)+1);
    });
    return {b,s,seen,frames};
  }
  const pathId=p=>p.map(R.coord).join('-');
  function encode(g){
    return {format:'understory/1',first:g.first,columns:Object.fromEntries(R.cells.filter(i=>g.start[i]).map(i=>[R.coord(i),g.start[i]])),moves:g.moves.map(pathId)};
  }
  function decode(data){
    if(!data||data.format!=='understory/1'||!['F','A'].includes(data.first)||!data.columns||Array.isArray(data.columns)||typeof data.columns!=='object'||!Array.isArray(data.moves)||data.moves.length>600)throw Error('棋谱格式无效。请使用 understory/1 JSON。');
    const valid=new Set(R.cells.map(R.coord)),entries=Object.entries(data.columns);
    if(!entries.length||entries.some(([k,v])=>!valid.has(k)||typeof v!=='string'||!(/^[FA]{1,64}$/).test(v))||entries.reduce((n,e)=>n+e[1].length,0)>128)throw Error('初始柱序或坐标无效。');
    const start=R.arrangement(data.columns),moves=[],seen=new Map([[R.key(start,data.first),1]]);
    let b=start,s=data.first;
    for(const [i,str] of data.moves.entries()){
      const match=R.legal(b,s).find(m=>pathId(m)===str);
      if(R.result(b,s,seen)||!match)throw Error('第 '+(i+1)+' 手非法或超出终局。');
      moves.push(match);b=R.apply(b,match);s=R.other(s);
      const k=R.key(b,s);seen.set(k,(seen.get(k)||0)+1);
    }
    return {start,first:data.first,moves};
  }
  return {segment,state,pathId,encode,decode};
})();
if(typeof module!=='undefined')module.exports=Ledger;
