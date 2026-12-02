/* A cane is a clipped unit cross-section. Children draw in recipe order. */
(function (exports) {
  'use strict';
  const own = (o,k) => Object.prototype.hasOwnProperty.call(o,k);
  const inside = (v,lo,hi) => Number.isFinite(v) && v >= lo && v <= hi;
  const safeName = v => typeof v === 'string' && /^[a-z][a-z0-9_-]{0,35}$/.test(v);
  const esc = s => String(s).replace(/[<>&"']/g,c=>({'<':'&lt;','>':'&gt;','&':'&amp;','"':'&quot;',"'":'&apos;'}[c]));
  function requireValue(ok,message) { if(!ok) throw new Error(message); }
  function validate(r) {
    requireValue(r && r.version===1 && safeName(r.id),'配方版本或标识无效');
    for (const key of ['title','latin','note','number']) requireValue(typeof r[key]==='string' && r[key].length>0 && r[key].length<=200 && !/[\u0000-\u0008\u000b\u000c\u000e-\u001f]/.test(r[key]),'文字字段无效 '+key);
    requireValue(r.nodes && typeof r.nodes==='object' && !Array.isArray(r.nodes),'缺少节点表');
    const ids=Object.keys(r.nodes);
    const known=id=>safeName(id) && own(r.nodes,id);
    requireValue(ids.length>0 && ids.length<=64 && known(r.root),'根节点或节点数量无效');
    requireValue(Array.isArray(r.stages) && r.stages.length>=1 && r.stages.length<=8 && r.stages.every(known),'剖面序列无效');
    requireValue(Array.isArray(r.layout) && r.layout.length>=1 && r.layout.length<=12,'切片版面需要 1–12 个位置');
    for (const l of r.layout) {
      requireValue(l && inside(l.r,5,220) && inside(l.x,l.r+12,708-l.r) && inside(l.y,l.r+47,494-l.r) && inside(l.angle,-360,360),'切片超出版心或角度无效');
    }
    for (const id of ids) {
      const n=r.nodes[id];
      requireValue(known(id) && n && typeof n.label==='string' && n.label.length<=50 && /^#[0-9a-f]{6}$/i.test(n.fill),'节点格式或颜色无效 '+id);
      requireValue(!own(n,'points') || (Array.isArray(n.points) && n.points.length>=3 && n.points.length<=300 && n.points.every(p=>Array.isArray(p) && p.length===2 && p.every(v=>inside(v,-1,1)))),'多边形坐标无效 '+id);
      requireValue(Array.isArray(n.children) && n.children.length<=150,'子棒数量无效 '+id);
      for(const c of n.children) requireValue(c && known(c.ref) && inside(c.x,-2,2) && inside(c.y,-2,2) && inside(Math.abs(c.sx),.001,2) && inside(Math.abs(c.sy),.001,2) && Number.isFinite(c.sx) && Number.isFinite(c.sy) && inside(c.angle,-360,360),'子棒引用或变换无效 '+id);
    }
    const memo=new Map(),active=new Set();
    function visit(id) {
      requireValue(!active.has(id),'配方含循环 '+id);
      if(memo.has(id)) return memo.get(id);
      active.add(id);
      let count=1,depth=1;
      for (const c of r.nodes[id].children) {
        const child=visit(c.ref);
        count+=child.count; depth=Math.max(depth,1+child.depth);
      }
      active.delete(id);
      requireValue(depth<=12 && count<=15000,'配方展开超出预算 '+id);
      const value={count,depth};memo.set(id,value);return value;
    }
    for(const id of ids) visit(id);
    requireValue(memo.get(r.root).count*r.layout.length<=45000,'整版展开超出预算');
    return r;
  }
  function contains(n,x,y) {
    if(!n.points) return x*x+y*y<=1;
    let fill=false;
    for(let i=0,j=n.points.length-1;i<n.points.length;j=i++) {
      const [a,b]=n.points[i], [c,d]=n.points[j];
      const cross=(x-a)*(d-b)-(y-b)*(c-a);
      if(Math.abs(cross)<1e-10 && x>=Math.min(a,c) && x<=Math.max(a,c) && y>=Math.min(b,d) && y<=Math.max(b,d)) return true;
      if((b>y)!==(d>y) && x < (c-a)*(y-b)/(d-b)+a) fill=!fill;
    }
    return fill;
  }
  function sample(r,id,x,y) {
    const node=r.nodes[id];
    if(!contains(node,x,y)) return null;
    for(let i=node.children.length-1;i>=0;i--) {
      const c=node.children[i], t=c.angle*Math.PI/180, dx=x-c.x, dy=y-c.y;
      const color=sample(r,c.ref,(dx*Math.cos(t)+dy*Math.sin(t))/c.sx,(-dx*Math.sin(t)+dy*Math.cos(t))/c.sy);
      if(color!==null) return color;
    }
    return node.fill;
  }
  const geometry=n=>n.points ? '<polygon fill-rule="evenodd" clip-rule="evenodd" points="'+n.points.map(p=>p.join(',')).join(' ')+'"/>' : '<circle r="1"/>';
  function definitions(r,p) {
    return '<defs>'+Object.entries(r.nodes).map(([id,n])=>{
      const shape=geometry(n), name=p+id;
      const children=n.children.map(c=>'<use href="#'+p+c.ref+'" transform="translate('+c.x+' '+c.y+') rotate('+c.angle+') scale('+c.sx+' '+c.sy+')"/>').join('');
      const clip=n.children.length?'<clipPath id="'+name+'_clip">'+shape+'</clipPath>':'';
      return clip+'<g id="'+name+'"><g fill="'+n.fill+'">'+shape+'</g>'+(children?'<g clip-path="url(#'+name+'_clip)">'+children+'</g>':'')+'</g>';
    }).join('')+'</defs>';
  }
  const use=(id,x,y,r,a=0)=>'<use href="#'+id+'" transform="translate('+x+' '+y+') rotate('+a+') scale('+r+')"/>';
  const open=(w,h,title)=>'<svg xmlns="http://www.w3.org/2000/svg" width="'+w+'" height="'+h+'" viewBox="0 0 '+w+' '+h+'" role="img" aria-label="'+esc(title)+'"><title>'+esc(title)+'</title>';
  function plate(r,p='art_') {
    validate(r);
    const marks=r.layout.map(l=>{
      let lines='';
      for(let i=0;i<48;i++){
        const long=i%6===0, a=i*Math.PI/24;
        const x=l.x+Math.cos(a)*(l.r+6), y=l.y+Math.sin(a)*(l.r+6);
        lines+='<path d="M'+x.toFixed(2)+' '+y.toFixed(2)+'l'+(Math.cos(a)*(long?5:1.6)).toFixed(2)+' '+(Math.sin(a)*(long?5:1.6)).toFixed(2)+'"/>';
      }
      return '<circle cx="'+l.x+'" cy="'+l.y+'" r="'+(l.r+3)+'"/>'+lines;
    }).join('');
    return open(720,540,r.title+' · '+r.latin)+definitions(r,p)+'<rect width="720" height="540" fill="#172b2a"/><g stroke="#677568" opacity=".44" fill="none" stroke-width=".65"><path d="M23 23h674v494H23zM23 42h674M23 495h674"/>'+marks+'</g><g font-family="monospace" font-size="9" letter-spacing="1.2" fill="#c0c0a4"><text x="34" y="35">CANE BESTIARY</text><text x="685" y="35" text-anchor="end">PLATE '+esc(r.number)+'</text><text x="34" y="510">'+esc(r.latin.toUpperCase())+'</text><text x="685" y="510" text-anchor="end">TRANSVERSE SECTIONS</text></g>'+r.layout.map(l=>use(p+r.root,l.x,l.y,l.r,l.angle)).join('')+'</svg>';
  }
  function section(r,id,p='sec_') {
    validate(r); requireValue(own(r.nodes,id),'未知节点');
    return open(120,120,r.nodes[id].label)+definitions(r,p)+use(p+id,60,60,52)+'</svg>';
  }
  function lineage(r,p='gen_') {
    validate(r);
    const w=152*r.stages.length;
    return open(w,180,r.title+' · 剖面')+definitions(r,p)+'<rect width="100%" height="100%" fill="#172b2a"/>'+r.stages.map((id,i)=>use(p+id,76+i*152,80,52)+'<text x="'+(76+i*152)+'" y="155" fill="#eddfc5" font-family="sans-serif" text-anchor="middle">'+esc(r.nodes[id].label)+'</text>').join('')+'</svg>';
  }
  Object.assign(exports,{validate,sample,section,plate,lineage});
})(typeof module!=='undefined'?module.exports:(window.Cane={}));
