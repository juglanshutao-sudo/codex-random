/* All coordinates and exported SVG user units are millimetres. */
const Gore = (() => {
  const defaults = { D:300, d:150, h:200, dx:75, dy:0, n:24, angle:0, tab:10 };
  const limits = {D:[20,600], d:[20,600], h:[10,600], dx:[-300,300], dy:[-300,300], n:[6,72], angle:[-360,360], tab:[0,30]};
  const labels = {D:'大口直径',d:'小口直径',h:'垂直高度',dx:'X 偏心',dy:'Y 偏心',n:'分段数',angle:'起缝角',tab:'搭边宽度'};
  const dist = (a,b) => Math.hypot(...a.map((v,k)=>v-b[k]));
  const cross=(a,b,c)=>(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]);
  function validate(p) {
    for(const [k,[lo,hi]] of Object.entries(limits)){
      if(!Number.isFinite(p[k]) || p[k]<lo || p[k]>hi) throw Error(labels[k]+'须在 '+lo+' 至 '+hi+' 之间。');
    }
    if(!Number.isInteger(p.n)) throw Error('分段数须为整数。');
    if(p.d>p.D) throw Error('小口直径须小于或等于大口直径。');
  }
  function third(a,b,r,s){
    const len=dist(a,b), u=(b[0]-a[0])/len, v=(b[1]-a[1])/len;
    const x=(len*len+r*r-s*s)/(2*len);
    const y=Math.sqrt(Math.max(0,(r-x)*(r+x)));
    return [a[0]+u*x-v*y,a[1]+v*x+u*y];
  }
  // Fixed field order makes saved, imported and freshly entered jobs share one mark.
  function jobId(p){
    validate(p);
    const signature=['GORE1',...Object.keys(defaults).map(key=>String(p[key]))].join('|');
    let hash=14695981039346656037n;
    for(const c of signature)hash=BigInt.asUintN(64,(hash^BigInt(c.charCodeAt(0)))*1099511628211n);
    const hex=hash.toString(16).toUpperCase().padStart(16,'0');
    return 'EG-'+hex.slice(0,8)+'-'+hex.slice(8);
  }
  function unfold(p){
    validate(p);
    const rings=[[],[]], B=[[0,0]], U=[];
    for(let i=0;i<=p.n;i++){
      const t=(p.angle/180+2*(i%p.n)/p.n)*Math.PI;
      rings[0].push([p.D/2*Math.cos(t),p.D/2*Math.sin(t),0]);
      rings[1].push([p.dx+p.d/2*Math.cos(t),p.dy+p.d/2*Math.sin(t),p.h]);
    }
    const [b,u]=rings;
    U.push([0,-dist(b[0],u[0])]);
    for(let i=0;i<p.n;i++){
      B.push(third(B[i],U[i],dist(b[i],b[i+1]),dist(u[i],b[i+1])));
      U.push(third(B[i+1],U[i],dist(b[i+1],u[i+1]),dist(u[i],u[i+1])));
    }
    const phi=Math.atan2(B[p.n][1],B[p.n][0]);
    function rotate(a){
      return [a[0]*Math.cos(phi)+a[1]*Math.sin(phi),-a[0]*Math.sin(phi)+a[1]*Math.cos(phi)];
    }
    const bottom=B.map(rotate), upper=U.map(rotate);
    const bevel=Math.min(p.tab,U[0][1]*-0.22);
    const flap=p.tab?[B[0],[-p.tab,-bevel],[-p.tab,U[0][1]+bevel],U[0]].map(rotate):[];
    // A wide allowance on a nearly closed, shallow cone can cross the other cut edge.
    if(flap.length){
      const shell=[...bottom,...upper.slice().reverse()];
      const intersects=(a,b,c,d)=>cross(a,b,c)*cross(a,b,d)<-1e-9 && cross(c,d,a)*cross(c,d,b)<-1e-9;
      for(let i=0;i<shell.length-1;i++){
        for(let j=0;j<3;j++) if(intersects(shell[i],shell[i+1],flap[j],flap[j+1]))
          throw Error('搭边与裁边相交，请减小搭边宽度或调整起缝角。');
      }
    }
    const pts=bottom.concat(upper,flap), xs=pts.map(a=>a[0]), ys=pts.map(a=>a[1]);
    const x=Math.min(...xs)-12, y=Math.min(...ys)-12;
    const width=Math.max(180,Math.ceil(Math.max(...xs)-x+12)),height=Math.ceil(Math.max(...ys)-y+45);
    const rows=[];
    for(let i=0;i<p.n;i++){
      const triangle=(suffix,edges)=>edges.forEach(([key,P,Q,A,C])=>rows.push({id:String(i+1).padStart(2,'0')+suffix,edge:key,xyz:dist(P,Q),flat:dist(A,C),a:A,b:C}));
      triangle('a', [['B'+i+'-B'+(i+1),b[i],b[i+1],bottom[i],bottom[i+1]],['B'+(i+1)+'-U'+i,b[i+1],u[i],bottom[i+1],upper[i]],['U'+i+'-B'+i,u[i],b[i],upper[i],bottom[i]]]);
      triangle('b', [['U'+i+'-U'+(i+1),u[i],u[i+1],upper[i],upper[i+1]],['U'+(i+1)+'-B'+(i+1),u[i+1],b[i+1],upper[i+1],bottom[i+1]],['B'+(i+1)+'-U'+i,b[i+1],u[i],bottom[i+1],upper[i]]]);
    }
    return {p,id:jobId(p),bottom,upper,rings,flap,x,y,width,height,rows,
      gens:b.map((v,i)=>dist(v,u[i])),error:Math.max(...rows.map(e=>Math.abs(e.xyz-e.flat))),
      gaps:[p.D,p.d].map(D=>D*(Math.PI-p.n*Math.sin(Math.PI/p.n)))};
  }
  return {defaults,limits,labels,dist,unfold,jobId};
})();
if(typeof module!=='undefined') module.exports=Gore;
