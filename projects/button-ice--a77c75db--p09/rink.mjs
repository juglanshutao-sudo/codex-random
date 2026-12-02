import {ICE,score,simulate} from './game.mjs';

export function rink(canvas) {
  const ctx=canvas.getContext('2d');
  let last=null, zoom=false, transform;
  function draw(options) {
    last=options;
    const box=canvas.getBoundingClientRect(), width=box.width, height=box.height;
    if (!width || !height) return;
    const dpr=Math.min(2,window.devicePixelRatio||1);
    if(canvas.width!==Math.round(width*dpr)||canvas.height!==Math.round(height*dpr)) {
      canvas.width=Math.round(width*dpr); canvas.height=Math.round(height*dpr);
    }
    ctx.setTransform(dpr,0,0,dpr,0,0);
    const gutter=width<400?9:15;
    const marginY=height<280?22:35;
    const low=zoom?5.78:0, high=zoom?10.10:ICE.length;
    const unit=Math.min((width-gutter*2)/(high-low),(height-marginY*2)/(2*ICE.side));
    const x=v=>(width-(high-low)*unit)/2+(v-low)*unit;
    const y=v=>height/2+v*unit;
    transform={x0:x(0),y0:y(0),unit};
    const line=(x1,y1,x2,y2,color,size=1,dash=[])=>{
      ctx.beginPath();ctx.strokeStyle=color;ctx.lineWidth=size;ctx.setLineDash(dash);
      ctx.moveTo(x1,y1);ctx.lineTo(x2,y2);ctx.stroke();ctx.setLineDash([]);
    };
    function circle(cx,cy,r,color,stroke=null,sw=1) {
      ctx.beginPath();ctx.arc(cx,cy,r,0,Math.PI*2);if(color){ctx.fillStyle=color;ctx.fill();}
      if(stroke){ctx.lineWidth=sw;ctx.strokeStyle=stroke;ctx.stroke();}
    }
    function label(text,xx,yy,size,color,align='left') {
      ctx.font='600 '+size+'px ui-monospace,monospace';ctx.fillStyle=color;ctx.textAlign=align;ctx.fillText(text,xx,yy);
    }
    ctx.fillStyle='#d9e4e1';ctx.fillRect(0,0,width,height);
    for(let i=0;i<width+height;i+=11)line(i,0,i-height,height,'#d4dfdc',.7);
    const left=x(low),right=x(high),top=y(-ICE.side),base=y(ICE.side);
    ctx.fillStyle='#a6bbb9';ctx.fillRect(left-2,top-3,right-left+4,base-top+9);
    const ice=ctx.createLinearGradient(0,top,0,base);ice.addColorStop(0,'#edf4ed');ice.addColorStop(.55,'#f9f8eb');ice.addColorStop(1,'#e7eee9');
    ctx.fillStyle=ice;ctx.fillRect(left,top,right-left,base-top);
    ctx.save();ctx.beginPath();ctx.rect(left,top,right-left,base-top);ctx.clip();
    for(let i=0;i<120;i++){
      const xx=left+((i*277)%101)/101*(right-left), yy=top+((i*149)%97)/97*(base-top);
      line(xx,yy,xx+4+((i*17)%28),yy-((i*3)%4),'rgba(75,109,109,.08)',.6);
    }
    circle(x(ICE.tee),y(0),ICE.house*unit,'#487d87');
    circle(x(ICE.tee),y(0),ICE.house*unit*2/3,'#f3f2df');
    circle(x(ICE.tee),y(0),ICE.house*unit/3,'#c76452');
    circle(x(ICE.tee),y(0),ICE.house*unit/9,'#faf7e8');
    line(left,y(0),right,y(0),'#37596980',.8);
    for(const [v,color,sw] of [[ICE.hog,'#89534d',3],[ICE.back,'#536f77',1.5],[ICE.tee,'#4e5c6666',.85],[ICE.launch,'#67818670',1]])line(x(v),top,x(v),base,color,sw);
    for(let i=0;i<=102;i++) {
      const px=x(i/10);line(px,top,px,top+(i%10===0?6:2),'#66868199',.75);
      line(px,base,px,base-(i%10===0?6:2),'#66868199',.75);
    }
    if(!zoom){
      const xx=x(1.22),yy=y(-1.35);
      label('BUTTON',xx,yy,Math.max(10,unit*.27),'#748f8d');
      label('ICE',xx,yy+unit*.30,Math.max(10,unit*.27),'#748f8d');
      line(xx,yy+unit*.41,xx+unit*.9,yy+unit*.41,'#879e99',1);
    }
    const {stones,trace,ghost,team,outline}=options;
    let landing = null;
    if(ghost){
      const simulated=simulate([],team,ghost,'ghost',true);
      const path=simulated.frames.map(f=>f[0]).filter(Boolean);
      ctx.beginPath();ctx.lineWidth=1.5;ctx.strokeStyle='#215858';ctx.setLineDash([4,5]);
      path.forEach((s,i)=>i?ctx.lineTo(x(s.x),y(s.y)):ctx.moveTo(x(s.x),y(s.y)));ctx.stroke();ctx.setLineDash([]);
      landing=simulated.stones[0];
    }
    if(trace?.length){ctx.beginPath();ctx.strokeStyle='rgba(16,95,116,.55)';ctx.lineWidth=2;
      trace.forEach((p,i)=>i?ctx.lineTo(x(p.x),y(p.y)):ctx.moveTo(x(p.x),y(p.y)));ctx.stroke();}
    const marks=outline?score(stones).ids:[];
    const drawStone=s=>{
      const xx=x(s.x),yy=y(s.y),r=ICE.stone*unit,red=s.team==='red';
      if(marks.includes(s.id)){circle(xx,yy,r+3,null,'#183a43',1);circle(xx,yy,r+5,null,'#c8a561',1.2);}
      circle(xx+1,yy+2,r+1,'rgba(29,49,51,.23)');
      circle(xx,yy,r,'#536468','#354c50',.85);
      circle(xx,yy-r*.12,r*.82,red?'#c65745':'#286f8a');
      circle(xx-r*.21,yy-r*.25,r*.42,red?'#db7660':'#4a92a7');
      ctx.save();ctx.translate(xx,yy-r*.06);ctx.rotate(red?-.48:.48);
      line(-r*.53,-r*.09,r*.4,-r*.09,'#172e38',Math.max(1.8,r*.34));
      line(-r*.5,-r*.15,r*.38,-r*.15,red?'#ffd9a6':'#d8f6f2',Math.max(1,r*.19));
      ctx.restore();
    };
    stones.forEach(drawStone);
    if (landing) {
      const cx=x(landing.x), cy=y(landing.y), gap=Math.max(8,unit*ICE.stone+4);
      for (const [dx,dy] of [[-1,-1],[1,-1],[-1,1],[1,1]]) {
        const px=cx+dx*gap, py=cy+dy*gap;
        line(px,py,px-dx*4,py,'#103f44',2);
        line(px,py,px,py-dy*4,'#103f44',2);
      }
    }
    if(ghost && !zoom)drawStone({x:ICE.launch,y:0,team});
    ctx.restore();
    const font=width<460?10:11;
    label(zoom?'HOUSE / DETAIL':'SHEET 01',left,top-8,font,'#47646a');
    label('BUTTON',x(ICE.tee),top-8,font,'#47646a','center');
    if(!zoom)label('HOG LINE',x(ICE.hog),base+15,font,'#536e70','center');
    label('BACK',x(ICE.back),base+15,font,'#536e70','center');
  }
  new ResizeObserver(()=>{if(last)draw(last);}).observe(canvas);
  return {draw,setZoom(value){zoom=value;if(last)draw(last);},
    point(clientX,clientY){const r=canvas.getBoundingClientRect();return [(clientX-r.left-transform.x0)/transform.unit,(clientY-r.top-transform.y0)/transform.unit];}};
}
