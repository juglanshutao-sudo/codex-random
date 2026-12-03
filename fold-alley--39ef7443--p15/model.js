'use strict';
const StreetView=(()=>{
  const {pose,engraving,fmt,esc,sheet}=Alley;
  const pts=arr=>arr.map(p=>p.map(fmt).join(',')).join(' ');
  const poly=(p,fill,stroke='#696b59',sw=.95)=>'<polygon points="'+pts(p)+'" fill="'+fill+'" stroke="'+stroke+'" stroke-width="'+sw+'" stroke-linejoin="round"/>';
  const line=(p,color,width=1,dash='')=>'<polyline points="'+pts(p)+'" fill="none" stroke="'+color+'" stroke-width="'+width+'" stroke-linejoin="round" stroke-linecap="round"'+(dash?' stroke-dasharray="'+dash+'"':'')+'/>';
  function icon(b){
    const w=30,h=19, small={...b,w:30,h:23};
    return '<svg viewBox="0 0 37 29" aria-hidden="true">'+poly([[3,26],[3,7],[3+w,7],[3+w,26]],'#f7f2df','#536357',1)+poly([[3,7],[7,3],[36,3],[33,7]],'#d5ddc9','#536357',1)+engraving(small).map(p=>line(p.map(([x,z])=>[3+x,26-z*h/23]),'#536357',.65)).join('')+'</svg>';
  }
  function model(s,selected){
    const empty=pose({h:0,d:0},s.angle), uy=empty.uy, uz=empty.uz;
    const Q=(x,y,z)=>[.934*x-.357*y,.145*x+.379*y-.914*z];
    const bk=(x,t)=>[x,t*uy,t*uz],fl=(x,t)=>[x,t,0];
    const edge=[[0,0,0],[297,0,0],bk(0,105),bk(297,105),fl(0,105),fl(297,105)];
    const bounds=edge.map(p=>Q(...p)),xx=bounds.map(p=>p[0]),yy=bounds.map(p=>p[1]);
    const cx=(Math.min(...xx)+Math.max(...xx))/2,cy=(Math.min(...yy)+Math.max(...yy))/2;
    const scale=Math.min(2.27,745/(Math.max(...xx)-Math.min(...xx)),370/(Math.max(...yy)-Math.min(...yy)));
    const P=(...p)=>{const [x,y]=Q(...p);return [425+(x-cx)*scale,244+(y-cy)*scale];};
    const project=p=>p.map(v=>P(...v));
    const piece=(p,color,stroke,sw)=>poly(project(p),color,stroke,sw);
    const trace=(p,color,sw,dash)=>line(project(p),color,sw,dash);
    const street=[...s.buildings].sort((a,b)=>a.x-b.x);
    const top=[[0,0,0],bk(0,105),bk(297,105),[297,0,0]],floor=[[0,0,0],[297,0,0],fl(297,105),fl(0,105)];
    let a='<svg viewBox="0 0 850 490" xmlns="http://www.w3.org/2000/svg" aria-label="Folded paper street at '+s.angle+' degrees"><defs><filter id="soft" x="-25%" y="-30%" width="150%" height="170%"><feGaussianBlur stdDeviation="6"/></filter></defs>';
    a+='<g transform="translate(4 9)" opacity=".25" filter="url(#soft)">'+piece(floor,'#424a38','none')+'</g>';
    // Even-odd holes expose the material vacated by inverted strips.
    const loop=p=>'M'+pts(project(p)).replaceAll(' ',' L')+' Z ';
    for(const side of ['back','floor']){
      const f=side==='back'?bk:fl,face=side==='back'?top:floor;
      const holes=street.map(b=>loop([f(b.x,0),f(b.x+b.w,0),f(b.x+b.w,side==='back'?b.h:b.d),f(b.x,side==='back'?b.h:b.d)])).join('');
      const fill=side==='back'?'#ede6d2':'#f9f2de';
      a+='<path d="'+loop(face)+holes+'" fill="'+fill+'" fill-rule="evenodd"/>';
      // Uncut perimeter and each pair of side slits. The spine is drawn by material interval below.
      a+=trace([f(0,0),f(0,105),f(297,105),f(297,0)],'#686851',1.2);
      for(const b of street)for(const x of [b.x,b.x+b.w])a+=trace([f(x,0),f(x,side==='back'?b.h:b.d)],'#8f907b',.9);
    }
    let end=0;
    for(const b of street){a+=trace([fl(end,0),fl(b.x,0)],'#989b83',.95);end=b.x+b.w;}
    a+=trace([fl(end,0),fl(297,0)],'#989b83',.95);
    function building(b,index){
      const p=pose(b,s.angle),x=b.x,X=x+b.w,active=b.id===selected;
      const point=(u,v)=>[u,...v];
      const face=(u,z)=>[x+u,b.d+z*uy,z*uz];
      const outer=[point(x,p.back),point(X,p.back),point(X,p.ridge),point(x,p.ridge)];
      const front=[face(0,0),face(b.w,0),face(b.w,b.h),face(0,b.h)];
      let g='<g data-select="'+b.id+'" style="cursor:pointer"><title>'+esc(b.name)+'</title>';
      // In the flattened pose the same polygon has zero height in world space but full material area.
      g+=piece(outer,active?'#f1d9ad':'#e8dcbb','#77715a',1);
      const band=point(x,p.back);
      for(let k=2;k<b.d;k+=4)g+=trace([[x,band[1]+k,band[2]],[X,band[1]+k,band[2]]],active?'#cdba96':'#d4c8a9',.5);
      g+=piece(front,active?'#f5d6b0':['#f1e3c7','#efe6d0','#e8e4c9'][index%3],active?'#8c4a31':'#6e6954',1.25);
      for(const path of engraving(b))g+=trace(path.map(([u,z])=>face(u,z)),active?'#895039':'#77745b',.83);
      g+=trace([point(x,p.ridge),point(X,p.ridge)],active?'#a24d2e':'#77715a',1.4);
      return g+'</g>';
    }
    street.forEach((b,i)=>a+=building(b,i));
    // A fixed 20 mm length along the sheet's x axis.
    const gp=[38,445],gx=gp[0]+20*scale*.934,gy=gp[1]+20*scale*.145;
    a+=line([[gp[0],gp[1]-3],[...gp],[gx,gy],[gx,gy-3]],'#435240',1.4)+'<text x="'+gp[0]+'" y="465" fill="#435240" font-family="monospace" font-size="10">20 mm</text>';
    const sel=street.find(b=>b.id===selected);
    if(sel){
      const p=pose(sel,s.angle),anchor=P(sel.x+sel.w*.5,...p.ridge),tx=Math.max(58,Math.min(792,anchor[0]+10)),ty=Math.max(32,anchor[1]-56);
      a+=line([anchor,[tx,ty+5]],'#914221',1.2)+'<circle cx="'+fmt(anchor[0])+'" cy="'+fmt(anchor[1])+'" r="2.6" fill="#a44828"/><rect x="'+fmt(tx-30)+'" y="'+fmt(ty-10)+'" width="60" height="17" rx="2" fill="#f6f2df" stroke="#ad9c7e" stroke-width=".6"/><text x="'+fmt(tx)+'" y="'+fmt(ty+2)+'" text-anchor="middle" fill="#834025" font-size="9" font-family="monospace">H '+sel.h+' mm</text>';
    }
    return a+'</svg>';
  }
  return {icon,model};
})();
