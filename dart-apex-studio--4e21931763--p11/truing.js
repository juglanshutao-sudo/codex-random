/* Fold around the sewn stop, blend the local CLOSED seam and unfold its dart cap.
   All constructions are in model millimetres. Return original panel geometry separately. */
const DartTruing = (() => {
  const sub=(a,b)=>[a[0]-b[0],a[1]-b[1]];
  const add=(p,v,n)=>[p[0]+n*v[0],p[1]+n*v[1]];
  const dot=(a,b)=>a[0]*b[0]+a[1]*b[1];
  const cross=(a,b)=>a[0]*b[1]-a[1]*b[0];
  const norm=v=>Math.hypot(...v);
  function unit(v){
    const n=norm(v);
    if(n<1e-8)throw Error('省口切向退化，请移动切口或修改控制点。');
    return v.map(c=>c/n);
  }
  const reverse=c=>c.slice().reverse();
  const reversePath=curves=>curves.slice().reverse().map(reverse);
  const tangentStart=c=>unit(sub(c[1],c[0]));
  const tangentEnd=c=>unit(sub(c.at(-1),c.at(-2)));
  function reflect(p,origin,direction){
    const v=sub(p,origin),d=dot(v,direction);
    return [origin[0]+2*d*direction[0]-v[0],origin[1]+2*d*direction[1]-v[1]];
  }
  function smooth(a,b,atA,atB){
    const handle=norm(sub(a,b))/3;
    return [a,add(a,atA,handle),add(b,atB,-handle),b];
  }
  // Split a bounded local neighbourhood on each adjacent seam, preserving its far parts.
  function localPair(g,c,end){
    const walk=end?reverse(c):c;
    const length=g.flatten(walk).slice(1).reduce((a,p,i,rest)=>a+norm(sub(p,i?rest[i-1]:walk[0])),0);
    const reach=Math.min(18,length*.4);
    let lo=0,hi=1;
    for(let i=0;i<32;i++){
      const mid=(lo+hi)/2,half=g.flatten(g.split(walk,mid)[0]);
      const d=half.slice(1).reduce((a,p,k)=>a+norm(sub(p,half[k])),0);
      if(d<reach)lo=mid;else hi=mid;
    }
    const [near,far]=g.split(walk,(lo+hi)/2);
    return end?[reverse(far),reverse(near)]:[near,far];
  }
  // Bernstein scalar ray-line equation. Its derivative's two roots partition monotone spans.
  function rootsOn(c,o,ray,g){
    const f=c.map(p=>cross(sub(p,o),ray));
    const evalAt=t=>cross(sub(g.split(c,t)[1][0],o),ray);
    let cuts=[0,1];
    if(c.length===4){
      const [a,b,d,e]=f,A=-a+3*b-3*d+e,B=2*(a-2*b+d),C=b-a;
      if(Math.abs(A)<1e-11){if(Math.abs(B)>1e-11)cuts.push(-C/B);}
      else if(B*B-4*A*C>=0){
        const s=Math.sqrt(B*B-4*A*C);
        cuts.push((-B+s)/(2*A),(-B-s)/(2*A));
      }
    }
    cuts=[...new Set(cuts.filter(t=>t>=0&&t<=1))].sort((a,b)=>a-b);
    const roots=cuts.filter(t=>Math.abs(evalAt(t))<1e-8);
    for(let i=1;i<cuts.length;i++){
      let a=cuts[i-1],b=cuts[i],v=evalAt(a);
      if(v*evalAt(b)>=0)continue;
      for(let j=0;j<48;j++){
        const m=(a+b)/2;
        if(v*evalAt(m)>0)a=m;else b=m;
      }
      roots.push((a+b)/2);
    }
    return roots.filter(t=>dot(sub(g.split(c,t)[1][0],o),ray)>0);
  }
  function trueDart(g,r,direction){
    if(!['fixed','moving'].includes(direction))throw Error('请选择直口草样或有效的省量折向。');
    const S=r.tip,F=r.t,M=r.t2;
    const closedAngle=g.angle(sub(M,S),sub(F,S));
    const close=p=>g.rotate(p,S,closedAngle), open=p=>g.rotate(p,S,-closedAngle);
    if(norm(sub(F,S))<1||Math.abs(closedAngle)>Math.PI*.8)throw Error('缝止点过近，无法修顺省口。请减小退省尖。');
    const [pre,a]=localPair(g,r.fixed.at(-1),true),[bpost,post]=localPair(g,r.moved[0],false);
    const b=bpost.map(close), ldir=tangentEnd(a),rdir=tangentStart(b);
    const common=unit([ldir[0]+rdir[0],ldir[1]+rdir[1]]);
    const left=smooth(a[0],F,tangentStart(a),common);
    const right=smooth(F,b.at(-1),common,tangentEnd(b));
    const fixed=[...r.fixed.slice(0,-1),pre,left];
    const moving=[right.map(open),post,...r.moved.slice(1)];
    const towardsFixed=direction==='fixed';
    const receiver=towardsFixed?[reverse(left),reverse(pre)]:[right,post.map(close)];
    const midDir=unit(sub(r.mid,S)),legDir=unit(sub(F,S));
    // The crease seen on the folded receiver differs by half the sewn angle.
    const openCrease=add(S,midDir,1);
    const targetRay=unit(sub(towardsFixed?reflect(openCrease,S,legDir):close(reflect(openCrease,S,unit(sub(M,S)))),S));
    const matches=[];
    receiver.forEach((c,i)=>rootsOn(c,S,targetRay,g).forEach(t=>{
      const p=g.split(c,t)[1][0];
      if(matches.every(h=>norm(sub(h.p,p))>1e-5))matches.push({i,t,p});
    }));
    if(matches.length!==1)throw Error('折痕在本段净边上没有唯一交点。请反转省量折向、移远端点，或选直口草样。');
    const {i,t,p}=matches[0];
    const contact=[...receiver.slice(0,i)];
    if(t>1e-8)contact.push(g.split(receiver[i],t)[0]);
    if(!contact.length)throw Error('省量过小，折线无法分辨。');
    const fromReceiver=q=>towardsFixed?reflect(q,S,legDir):reflect(open(q),S,unit(sub(M,S)));
    const first=contact.map(c=>c.map(fromReceiver));
    const second=reversePath(first).map(c=>c.map(q=>reflect(q,S,midDir)));
    const cap=towardsFixed?[...first,...second]:reversePath([...first,...second]);
    const crease=first.at(-1).at(-1);
    const final=[...fixed,...cap,...moving],border=g.points(final).slice(0,-1);
    if(!g.simple(border)||!g.simple([S,...g.points(cap)])||
       !g.simple([...g.points(fixed),S,...g.points(moving).slice(0,-1)]))throw Error('展开省口与净边相交。请更换省量折向或调整切口。');
    const legA=norm(sub(F,S)),legB=norm(sub(M,S));
    const originalKink=Math.abs(g.angle(ldir,rdir))*180/Math.PI;
    const finishedKink=Math.abs(g.angle(tangentEnd(left),tangentStart(right)))*180/Math.PI;
    let capError=0;
    for(let k=0;k<contact.length;k++){
      const mate=reverse(second[second.length-1-k]);
      for(let j=0;j<contact[k].length;j++){
        const foldedFirst=towardsFixed?reflect(first[k][j],S,legDir):close(reflect(first[k][j],S,unit(sub(M,S))));
        const mirrored=reflect(mate[j],S,midDir);
        capError=Math.max(capError,norm(sub(foldedFirst,contact[k][j])),norm(sub(mirrored,first[k][j])));
      }
    }
    return {direction,cap,crease,contact,point:p,left,right,closedAngle,originalKink,finishedKink,capError,
      legA,legB,closure:norm(sub(close(M),F)),fixed,moving,final,border};
  }
  return {trueDart};
})();
if(typeof module!=='undefined')module.exports=DartTruing;
