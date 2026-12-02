/* Positions are in units of one leaf edge. Vertex indices stay attached to
   the paper while the flat-folded net is reflected at its three hinges. */
"use strict";
const FlexModel = (() => {
  const H = Math.sqrt(3) / 2;
  const vertex = k => [k / 2, k % 2 ? 0 : H];
  const raw = Array.from({length: 10}, (_, i) => [vertex(i), vertex(i + 1), vertex(i + 2)]);
  const close = (a,b) => Math.hypot(a[0]-b[0], a[1]-b[1]) < 1e-7;
  function reflect(p,a,b) {
    const dx=b[0]-a[0], dy=b[1]-a[1];
    const t=((p[0]-a[0])*dx+(p[1]-a[1])*dy)/(dx*dx+dy*dy);
    return [2*(a[0]+t*dx)-p[0], 2*(a[1]+t*dy)-p[1]];
  }
  function fold(hinges) {
    const leaves=raw.map(t=>t.map(v=>[...v]));
    const faceUp=Array(10).fill('F');
    for (const j of hinges) {
      const [,a,b]=leaves[j-1];
      for(let i=j;i<10;i++) {
        leaves[i]=leaves[i].map(p=>reflect(p,a,b));
        faceUp[i]=faceUp[i]==='F'?'R':'F';
      }
    }
    return {leaves,faceUp};
  }
  const first=fold([3,6,9]), second=fold([1,4,7]);
  function read(state, visible, underside) {
    const triangles=visible.map(id=>state.leaves[id-1].map(([x,y])=>[underside?-x:x,y]));
    const origin=triangles[0].find(p=>triangles.every(t=>t.some(q=>close(p,q))));
    if(!origin) throw Error('Folded sectors do not meet');
    return triangles.map((t,k)=>{
      const c=t.findIndex(p=>close(p,origin));
      let a=(c+1)%3,b=(c+2)%3;
      if((t[a][0]-origin[0])*(t[b][1]-origin[1])-(t[a][1]-origin[1])*(t[b][0]-origin[0])<0) [a,b]=[b,a];
      const x=t[a][0]+t[b][0]-2*origin[0], y=t[a][1]+t[b][1]-2*origin[1];
      let angle=(Math.atan2(y,x)*180/Math.PI+90+360)%360;
      if(angle>359.999) angle=0;
      const leaf=visible[k], up=state.faceUp[leaf-1];
      const side=underside?(up==='F'?'R':'F'):up;
      return {leaf,side,vertices:[c,a,b],angle};
    }).sort((a,b)=>a.angle-b.angle);
  }
  // At the closing seam, R1 meets R10. F10 becomes the inner
  // surface of leaf 1. The visible bottom of leaf 1 in state 2 is F10.
  const A=read(first,[1,2,4,5,7,8],false);
  const B=read(first,[2,3,5,6,8,9],true);
  const C=read(second,[10,3,4,6,7,9],true);
  const faces=[A,B,C];
  function entry(leaf,side) {
    for(let f=0;f<3;f++) {
      const slot=faces[f].findIndex(v=>v.leaf===leaf && v.side===side);
      if(slot>=0) return {face:f,slot,...faces[f][slot]};
    }
    return null;
  }
  function exposed(top,back) {
    const hidden=3-top-back;
    const phase=[1,2,3][hidden];
    const state=fold([phase,phase+3,phase+6]);
    const visible=faces[top].map(v=>v.leaf);
    const e=faces[top][0], underside=state.faceUp[e.leaf-1]!==e.side;
    // The next pinch closes the three hinges shared by pairs on the old back.
    // Mark their outer endpoints in the current view, including a flipped view.
    const rimHinges=[back+1, back+4, back+7].map(j=>state.leaves[j-1].slice(1));
    return read(state,visible,underside).map(v=>{
      const item=entry(v.leaf,v.side);
      // Local art vertex (center, left rim, right rim) to displayed vertex.
      const corner=state.leaves[v.leaf-1][v.vertices[1]];
      const pinch=rimHinges.some(edge=>edge.some(p=>close(p,corner)));
      return {...item,order:item.vertices.map(i=>v.vertices.indexOf(i)),pinch};
    });
  }
  return {H,raw,fold,faces,entry,exposed};
})();
if(typeof module!=='undefined') module.exports=FlexModel;
