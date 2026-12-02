/* The sheet contains kept paper (0) and paint openings (1). All coordinates
   address cell centres. The intact exterior rim is never editable. */
const BridgeGeometry = (() => {
  const W = 216, H = 144, SCALE = 0.5, RIM = 5;
  function inside(x, y) {
    return x >= RIM && x < W-RIM && y >= RIM && y < H-RIM;
  }
  function stroke(mask, a, b, width, value) {
    const radius = width / SCALE / 2, dx = b.x-a.x, dy = b.y-a.y;
    const squared = dx*dx + dy*dy, diameter = width / SCALE;
    let changed = 0;
    for (let y=Math.max(RIM, Math.floor(Math.min(a.y,b.y)-radius)); y<=Math.min(H-RIM-1,Math.ceil(Math.max(a.y,b.y)+radius)); y++) {
      for(let x=Math.max(RIM, Math.floor(Math.min(a.x,b.x)-radius)); x<=Math.min(W-RIM-1,Math.ceil(Math.max(a.x,b.x)+radius)); x++) {
        const ax=x-a.x, ay=y-a.y, dot=ax*dx+ay*dy;
        let nx, ny, distance, limit;
        if (dot>0 && dot<squared) {
          const cross=dx*ay-dy*ax;
          nx=-dy*cross; ny=dx*cross;
          distance=4*cross*cross; limit=diameter*diameter*squared;
        } else {
          const endpoint=dot>0?b:a;
          nx=x-endpoint.x; ny=y-endpoint.y;
          distance=4*(nx*nx+ny*ny); limit=diameter*diameter;
        }
        // Keep exactly one side of a tied pair of cell centres. Canonical
        // sheet axes make the result independent of endpoint drawing order.
        const boundary=distance===limit && (nx>0 || (nx===0 && ny>0));
        if ((distance<limit || boundary) && mask[y*W+x] !== value) {
          mask[y*W+x] = value;
          changed++;
        }
      }
    }
    return changed;
  }
  function compose(base, bridges) {
    const mask=base.slice();
    for (const {a,b,width} of bridges) stroke(mask,a,b,width,0);
    return mask;
  }
  function neighbors(i) {
    const x=i%W, n=[];
    if (x>0) n.push(i-1);
    if (x<W-1) n.push(i+1);
    if (i>=W) n.push(i-W);
    if (i<W*(H-1)) n.push(i+W);
    return n;
  }
  function analyze(mask) {
    const groups = new Int32Array(mask.length).fill(-1), sizes=[], queue = new Int32Array(mask.length);
    for (let i=0;i<mask.length;i++) if(!mask[i] && groups[i]<0) {
      let head=0, tail=1;
      const id=sizes.length;
      queue[0]=i; groups[i]=id;
      while(head<tail) for(const j of neighbors(queue[head++])) {
        if(!mask[j] && groups[j]<0) {groups[j]=id;queue[tail++]=j;}
      }
      sizes.push(tail);
    }
    return {groups,sizes,islands:sizes.length-1};
  }
  function suggestion({groups,islands}) {
    if(!islands) return null;
    // Multi-source wave from every frame-connected paper cell. Store the start
    // of each front, so the shortest grid span yields two editable endpoints.
    const queue=new Int32Array(groups.length), origin=new Int32Array(groups.length).fill(-1);
    let head=0,tail=0;
    for(let i=0;i<groups.length;i++) if(groups[i]===0){queue[tail++]=i;origin[i]=i;}
    const point=i=>({x:i%W,y:Math.floor(i/W)});
    while(head<tail) {
      const i=queue[head++];
      for(const j of neighbors(i)) {
        if(groups[j]>0) return {a:point(origin[i]), b:point(j), island:groups[j]};
        if(origin[j]===-1){origin[j]=origin[i];queue[tail++]=j;}
      }
    }
    return null;
  }
  function contours(mask) {
    // Oriented grid edges bound opening cells with the cut area on the right.
    // At a corner contact, the rightmost outgoing edge closes each outline.
    const stride=W+1, dirs=[1,stride,-1,-stride], edges=new Map();
    function edge(x,y,d) { const v=y*stride+x; edges.set(v,(edges.get(v)||0)|(1<<d)); }
    for(let y=0;y<H;y++) for(let x=0;x<W;x++) {
      const i=y*W+x;
      if (!mask[i]) continue;
      if(!y || !mask[i-W]) edge(x,y,0);
      if(x===W-1 || !mask[i+1]) edge(x+1,y,1);
      if(y===H-1 || !mask[i+W]) edge(x+1,y+1,2);
      if(!x || !mask[i-1]) edge(x,y+1,3);
    }
    let path='';
    while(edges.size) {
      const [start,bits]=edges.entries().next().value;
      let v=start, d=[0,1,2,3].find(n=>bits&(1<<n)), run=0;
      path+='M'+(v%stride)+' '+Math.floor(v/stride);
      while(true) {
        const remain=edges.get(v)&~(1<<d);
        if(remain) edges.set(v,remain); else edges.delete(v);
        v+=dirs[d]; run++;
        const options=edges.get(v)||0;
        const next=[(d+1)%4,d,(d+3)%4,(d+2)%4].find(n=>options&(1<<n));
        if(v===start || next!==d) {
          path+=['h','v','h','v'][d]+(d>=2?-run:run);
          run=0;
        }
        if(v===start) {path+='Z'; break;}
        if(next===undefined) throw new Error('轮廓未能闭合');
        d=next;
      }
    }
    return path;
  }
  function svg(mask) {
    return '<svg xmlns="http://www.w3.org/2000/svg" width="'+W*SCALE+'mm" height="'+H*SCALE+'mm" viewBox="0 0 '+W+' '+H+'"><title>Bridgecut stencil openings</title><path fill="#000" fill-rule="evenodd" d="'+contours(mask)+'"/></svg>';
  }
  return {W,H,SCALE,RIM,inside,stroke,compose,analyze,suggestion,contours,svg};
})();
if(typeof module!=='undefined') module.exports=BridgeGeometry;
