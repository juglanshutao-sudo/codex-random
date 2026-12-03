'use strict';
const Drawing = (() => {
  const esc = s => String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&apos;'})[c]);
  const n = x => Number(x.toFixed(2));
  const pt = p => p.map(n).join(' ');
  function geometry(s,t){
    const [x,y,a,b,c,d]=s.xy;
    if(s.kind==='C') return [(1-t)**2*x+2*t*(1-t)*a+t*t*c,(1-t)**2*y+2*t*(1-t)*b+t*t*d];
    const dx=a-x,dy=b-y,h=Math.hypot(dx,dy),u=Math.sin(Math.PI*t)**1.55;
    const side=Math.sin(Math.PI*2*t)*Math.sin(Math.PI*t)**0.35*c;
    return [x+dx*u+dy/h*side,y+dy*u-dx/h*side];
  }
  function frame(s,t) {
    const p=geometry(s,t), a=geometry(s,Math.max(0,t-.001)), b=geometry(s,Math.min(1,t+.001));
    const len=Math.hypot(b[0]-a[0],b[1]-a[1])||1,dx=(b[0]-a[0])/len,dy=(b[1]-a[1])/len;
    // Rings traverse the outline clockwise; an outward loop lies to the left.
    return {p,n:[dy,-dx],v:[dx,dy]};
  }
  function shape(m,selected,trace=null) {
    const green='#27594e',chain='#548375',rust='#a74c2f',paper='#fbf9ef';
    const bounds=[], anchors=new Map(), ends=new Map();
    let bodies='',loops='',links='',labels='',markers='';
    for(const s of m.units.values()) {
      const points=Array.from({length:101},(_,i)=>geometry(s,i/100)); bounds.push(...points);
      const path='M'+points.map(pt).join(' L')+(s.kind==='R'?' Z':'');
      const ink=s.kind==='R'?green:chain, active=s.num===selected;
      bodies+='<g data-step="'+s.num+'"><title>'+esc(s.id+' #'+s.num)+'</title><path d="'+path+'" fill="'+(s.kind==='R'?(active?'#e1ebdc':'#eef1e5'):'none')+'" stroke="'+ink+'" stroke-width="4.5" stroke-linecap="round" stroke-linejoin="round"/>';
      // Short diagonal ribs make the worked thread readable at print size.
      for(let i=0;i<Math.min(s.ds,52);i++) {
        const f=frame(s,(i+.5)/Math.min(s.ds,52)), [x,y]=f.p;
        const ax=f.n[0]*1.4+f.v[0]*.85,ay=f.n[1]*1.4+f.v[1]*.85;
        bodies+='<path d="M'+pt([x-ax,y-ay])+' l'+pt([2*ax,2*ay])+'" stroke="#c3d4be" stroke-width=".9"/>';
      }
      bodies+='</g>';
      for(const e of s.events.filter(e=>e.kind==='picot'||e.kind==='join')){
        const f=frame(s,e.after/s.ds), [x,y]=f.p;
        const offset=(w,h)=>[x+f.v[0]*w+f.n[0]*h,y+f.v[1]*w+f.n[1]*h];
        if(e.kind==='picot'){
          const l=s.kind==='R'?11:7, top=offset(0,l);
          anchors.set(e.value,top); bounds.push(top,offset(0,l+3));
          loops+='<path data-picot="'+esc(e.value)+'" d="M'+pt(offset(-1.5,0))+' C'+pt(offset(-9,l))+' '+pt(offset(-1,l+3))+' '+pt(top)+' C'+pt(offset(5,l+2))+' '+pt(offset(6,l-3))+' '+pt(offset(1.5,0))+'" fill="none" stroke="'+ink+'" stroke-width="1.7"><title>'+esc(e.value+' · E'+e.event)+'</title></path>';
        } else ends.set(e.event,offset(0,2));
      }
      let pos;
      if(s.kind==='R') pos=[s.xy[0]*.43+s.xy[2]*.57,s.xy[1]*.43+s.xy[3]*.57];
      else {const f=frame(s,.5);pos=[f.p[0]-f.n[0]*7,f.p[1]-f.n[1]*7];}
      bounds.push(pos);
      labels+='<g class="pick" data-step="'+s.num+'" aria-label="步骤 '+s.num+' '+esc(s.id)+'"><circle cx="'+n(pos[0])+'" cy="'+n(pos[1])+'" r="8.3" fill="'+(active?'#b45638':s.kind==='R'?green:paper)+'" stroke="'+(active?'#b45638':ink)+'" stroke-width=".8"/><text x="'+n(pos[0])+'" y="'+n(pos[1]+3.6)+'" fill="'+(s.kind==='R'||active?'white':green)+'" text-anchor="middle" font-size="10" font-weight="700">'+s.num+'</text></g>';
    }
    for(const j of m.joins) {
      const start=ends.get(j.event), end=anchors.get(j.value);
      const focus=trace?.join?.event===j.event, ok=j.status==='ok';
      const ink=ok?rust:'#7b5143',dash=ok?'3 2':'1 3';
      links+='<g data-join="'+j.event+'" opacity="'+(trace && !focus ? '.38' : '1')+'"><title>'+esc(api().witness(j))+'</title>';
      if(end) links+='<path d="M'+pt(start)+' L'+pt(end)+'" stroke="'+ink+'" stroke-width="1.8" stroke-dasharray="'+dash+'" fill="none"/>';
      links+='<circle cx="'+n(start[0])+'" cy="'+n(start[1])+'" r="2.8" fill="'+ink+'"/>';
      if(selected) links+='<circle data-hit="" cx="'+n(start[0])+'" cy="'+n(start[1])+'" r="4.5" fill="transparent"/>';
      links+='</g>';
      if(focus) {
        if(end) markers+='<path d="M'+pt(start)+' L'+pt(end)+'" fill="none" stroke="'+ink+'" stroke-width="2.8" '+(ok?'':'stroke-dasharray="2 3"')+' pointer-events="none"/>';
        markers+='<path data-join="'+j.event+'" data-use-marker="'+j.event+'" d="M'+pt([start[0],start[1]-4.8])+' l4.8 4.8 -4.8 4.8 -4.8 -4.8 Z" fill="'+rust+'" stroke="white" stroke-width="1.2"/>';
      }
    }
    const origin=trace?.ear && m.defs.get(trace.ear);
    if(origin){
      const point=anchors.get(trace.ear);
      const at=' cx="'+n(point[0])+'" cy="'+n(point[1])+'" r="5.2"';
      markers+='<g data-picot="'+esc(trace.ear)+'" data-origin-marker="'+origin.event+'"><circle'+at+' fill="none" stroke="#fff" stroke-width="4.5"/><circle'+at+' fill="transparent" stroke="#245e8a" stroke-width="2.5"/></g>';
    }
    const xs=bounds.map(p=>p[0]), ys=bounds.map(p=>p[1]);
    const extrema=(v,op)=>v.reduce((a,b)=>op(a,b));
    const minX=extrema(xs,Math.min)-15,minY=extrema(ys,Math.min)-15;
    const width=extrema(xs,Math.max)-minX+15,height=extrema(ys,Math.max)-minY+15;
    return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="'+[minX,minY,width,height].map(n).join(' ')+'" font-family="Arial,sans-serif" role="img" aria-label="编号环链施工图"><title>'+esc(m.title)+'</title>'+bodies+loops+links+labels+markers+'</svg>';
  }
  function api(){return typeof Picot==='undefined'?require('./engine'):Picot;}
  function detail(s){return s.kind==='RW'?'RW · '+api().faceName(s.face)+' → '+api().faceName(1-s.face):s.kind+' '+s.id+' · '+api().faceName(s.face)+' · '+s.tokens.join(' ')+' · '+(s.kind==='R'?'收环':'链毕');}
  function wrap(text,max=82){const rows=[];let row='',w=0;for(const c of text){const cw=c.codePointAt(0)>255?2:1;if(w+cw>max){rows.push(row);row='';w=0;}row+=c;w+=cw;}rows.push(row);return rows;}
  function sheet(m){
    const inner=shape(m,0).replace('<svg ','<svg x="80" y="83" width="600" height="340" ');
    const lines=[...wrap(m.note),...wrap(m.finish),'','施工顺序 · # 为图中编号，RW 为翻面'];
    for(const s of m.steps){
      lines.push(...wrap('#'+s.num+'   '+api().loc(s)+'   '+detail(s)));
      for(const e of s.events.filter(e=>e.kind==='join')) lines.push(...wrap('    接点 '+api().witness(e)));
    }
    const h=505+lines.length*22;
    return '<svg xmlns="http://www.w3.org/2000/svg" width="760" height="'+h+'" viewBox="0 0 760 '+h+'"><rect width="100%" height="100%" fill="#fbf9ef"/><g font-family="Arial,Noto Sans CJK SC,sans-serif" fill="#233d34"><text x="40" y="42" font-size="24" font-weight="bold">'+esc(m.title)+'</text><text x="40" y="67" font-size="13">PICOT LEDGER  /  '+m.ds+' DS · '+m.units.size+' 个环链 · '+m.joins.length+' 处接点 · '+m.errors.length+' 个引用错误</text>'+inner+'<text x="40" y="453" font-size="13">深色编号 环　浅色编号 链　小线圈 耳圈　橙色虚线 接点　线上的短纹为示意</text>'+lines.map((line,i)=>'<text xml:space="preserve" x="40" y="'+(484+i*22)+'" font-size="14">'+esc(line)+'</text>').join('')+'</g></svg>';
  }
  return {shape,sheet,esc,detail};
})();
if(typeof module!=='undefined') module.exports=Drawing;
