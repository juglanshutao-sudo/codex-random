// Derive the displayed locations from the same pre-move corners and successor
// that the rules engine uses. Face numbers and letters stay stable across replay.
(function(root){
 const E=root.Bud;
 const faceName=f=>'面 '+String(f+1).padStart(2,'0');
 const distinct=ring=>[...new Set(ring)].map(E.name).join('·');
 function describe(s,m){
   const rings=s.faces[m.f],split=m.a[0]===m.b[0],next=s.faces.length;
   const endpoint=([c,i])=>E.name(rings[c][i])+'·'+(i+1);
   const rest=rings.map((r,i)=>({r,i})).filter(({i})=>i!==m.a[0]&&i!==m.b[0]);
   const allocations=rest.map(({r,i},j)=>({index:i,label:r.length===1?'孤芽 '+distinct(r):'圈 '+(i+1)+'（'+distinct(r)+'）',dest:split&&(m.mask&(1<<j))?next:m.f}));
   const route=allocations.map(x=>x.label+(x.dest===m.f?' 留在':' 进入')+faceName(x.dest)).join('，');
   const result=E.advance(s,m);
   return {from:m.f,next,split,pair:endpoint(m.a)+'—'+endpoint(m.b),fromRing:m.a[0]+1,toRing:m.b[0]+1,bud:E.name(s.degree.length),allocations,route,
     focus:split&&m.mask?next:m.f,result,
     label:split?(route||'分出'+faceName(next)):'圈 '+(m.a[0]+1)+'＋'+(m.b[0]+1)+' 合圈'};
 }
 function faceLife(s,f){
    const ids=[...new Set(s.faces[f].flat())].filter(v=>s.degree[v]<3);
    return {buds:ids.map(E.name),lives:ids.reduce((n,v)=>n+3-s.degree[v],0)};
 }
 root.Ink={describe,faceName,faceLife};
 if(typeof module!=='undefined')module.exports=root.Ink;
})(globalThis);
