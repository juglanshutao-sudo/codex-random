/* Ellipse layout and review geometry, in artwork coordinates. */
const Letter = (() => {
  function layout(b, measure) {
    const lineHeight = b.size * 1.24;
    const maxRows = Math.max(1, Math.floor((b.h-8)/lineHeight));
    const tokens = b.text.match(/\n|[^\S\n]+|[\p{Script=Latin}\p{N}]+(?:['’\-][\p{Script=Latin}\p{N}]+)*|./gu) || [];
    let last;
    for (let count=1; count<=maxRows; count++) {
      const words = [...tokens], rows=[];
      for (let i=0; i<count; i++) {
        const dy=(i-(count-1)/2)*lineHeight;
        const edge=Math.abs(dy)+b.size*.51;
        const width=Math.max(0,b.w*Math.sqrt(Math.max(0,1-(edge/(b.h/2))**2))-b.size*.9);
        let row='';
        while (words.length) {
          const word=words[0];
          if (word==='\n') { words.shift(); break; }
          if (!row && !word.trim()) { words.shift(); continue; }
          if (measure((row+word).trimEnd(),b.size)<=width) {row+=words.shift();continue}
          if (!row && word.length>1) {
            const chars=[...word]; let fragment='';
            while(chars.length && measure(fragment+chars[0],b.size)<=width) fragment+=chars.shift();
            row=fragment;
            if (fragment) words[0]=chars.join('');
          }
          break;
        }
        rows.push({text:row.trimEnd(),dy,width});
      }
      last={rows,overflow:words.some(s=>s.trim()),remaining:words.join('')};
      if (!last.overflow) return last;
    }
    return last;
  }
  function tail(b,a) {
    const dx=a.x-b.x, dy=a.y-b.y;
    const norm=Math.hypot(dx/(b.w/2),dy/(b.h/2));
    if (norm<=1) return null;
    const angle=Math.atan2(dy/(b.h/2),dx/(b.w/2));
    const spread=Math.min(.23,9/Math.hypot(b.w/2*Math.sin(angle),b.h/2*Math.cos(angle)));
    const at=(v)=>({x:b.x+b.w/2*Math.cos(v),y:b.y+b.h/2*Math.sin(v)});
    return {p:at(angle),a,left:at(angle-spread),right:at(angle+spread)};
  }
  function crosses(s,t) {
    if (!s||!t) return false;
    const turn=(p,q,r)=>(q.x-p.x)*(r.y-p.y)-(q.y-p.y)*(r.x-p.x);
    return turn(s.p,s.a,t.p)*turn(s.p,s.a,t.a)<-1e-8 && turn(t.p,t.a,s.p)*turn(t.p,t.a,s.a)<-1e-8;
  }
  function covers(b,r) {
    const dx=Math.max(r.x-b.x,0,b.x-r.x-r.w)/(b.w/2);
    const dy=Math.max(r.y-b.y,0,b.y-r.y-r.h)/(b.h/2);
    return dx*dx+dy*dy<1;
  }
  return {layout,tail,crosses,covers};
})();
if (typeof module!=='undefined') module.exports=Letter;
