/* Original pilot chart, generated locally. Coordinates are diagrammatic. */
const PilotChart = (() => {
  const pins=[[.205,.287],[.745,.23],[.73,.714],[.22,.758]];
  const PI=Math.PI, tau=2*PI;
  function paint(canvas,w,state,selected) {
    const rect=canvas.getBoundingClientRect(), dpr=Math.min(2,window.devicePixelRatio||1);
    if(!rect.width || !rect.height)return;
    canvas.width=Math.round(rect.width*dpr);canvas.height=Math.round(rect.height*dpr);
    const ctx=canvas.getContext('2d');
    const width=760,height=390;
    ctx.setTransform(canvas.width/width,0,0,canvas.height/height,0,0);
    let seed=310398;
    const rand=()=>{seed=(Math.imul(1664525,seed)+1013904223)>>>0;return seed/4294967296;};
    const line=(pts,stroke,lw=1,fill=null,close=false)=>{
      ctx.beginPath();ctx.moveTo(...pts[0]);for(const point of pts.slice(1))ctx.lineTo(...point);
      if(close)ctx.closePath();if(fill){ctx.fillStyle=fill;ctx.fill();}
      if(stroke){ctx.lineWidth=lw;ctx.strokeStyle=stroke;ctx.stroke();}
    };
    const dot=(x,y,r,color)=>{ctx.beginPath();ctx.arc(x,y,r,0,tau);ctx.fillStyle=color;ctx.fill();};
    ctx.fillStyle='#b5d4cd';ctx.fillRect(0,0,width,height);
    for(let x=12;x<width;x+=40)line([[x,0],[x,height]],'#8eb5af',.45);
    for(let y=12;y<height;y+=40)line([[0,y],[width,y]],'#8eb5af',.45);
    for(let i=0;i<560;i++) {
      const x=rand()*width,y=rand()*height,len=1+rand()*8;
      line([[x,y],[x+len*.6,y-.65],[x+len,y]],'#91b6ae',.65);
    }
    for(let j=0;j<16;j++) {
      let x=rand()*width,y=rand()*height;
      ctx.fillStyle='#547c78';ctx.font='italic 8px Georgia';ctx.fillText(String(4+Math.floor(rand()*26)),x,y);
    }
    function island(x,y,rx,ry,k,buildings=true) {
      function shape(scale) {
        return Array.from({length:156},(_,i)=>{
          const a=i/156*tau;
          const contour=1+.21*Math.sin(3*a+k)+.08*Math.sin(5*a-2*k)+.06*Math.sin(8*a+k)+.04*Math.cos(15*a+k)+.018*Math.sin(39*a);
          return [x+Math.cos(a)*rx*contour*scale+.12*ry*Math.sin(2*a),y+Math.sin(a)*ry*contour*scale];
        });
      }
      for(const [size,color,edge] of [[1.24,null,'#81a8a0'],[1.17,'#a2c9bd','#82ac9e'],[1.1,'#c0d2bd','#a1b5a4'],[1,'#e9d9a8','#647f72'],[.89,'#d4d4ab','#adac85'],[.7,'#b6c49b','#9aab86'],[.49,'#9fb58b','#8da47b'],[.30,'#a5b58a','#899d78']])line(shape(size),edge,.9,color,true);
      const body=new Path2D(),points=shape(.92);
      body.moveTo(...points[0]);points.forEach(p=>body.lineTo(...p));body.closePath();
      ctx.save();ctx.clip(body);
      for(let i=0;i<Math.ceil(rx*ry/30);i++){
        const px=x+(rand()*2-1)*rx*1.3,py=y+(rand()*2-1)*ry*1.2;
        line([[px-1.4,py+1.7],[px+1.4,py-1.1]],'#8e9d75',.7);
      }
      for(let i=0;i<rx*.45;i++){
        const px=x+(rand()-.5)*rx*.93,py=y+(rand()-.5)*ry*.86;
        const tree=2+rand()*3.4;
        line([[px-tree*.55,py],[px,py-tree],[px+tree*.55,py]],'#647e68',.6,'#819676',true);
      }
      ctx.restore();
      if(buildings) {
        const bx=x+rx*.36,by=y+ry*.48;
        const road=[[bx-33,by-8],[bx-17,by-13],[bx+2,by-2],[bx+24,by+4]];
        line(road,'#d5bb87',3);line(road,'#a9936b',.6);
        function cottage(px,py,s) {
          line([[px,py],[px+s,py+1],[px+s,py+7],[px,py+6]],'#6d7361',.7,'#f3e9c5',true);
          line([[px-2,py],[px+2,py-4],[px+s+2,py-3],[px+s,py+1]],'#725947',.65,'#b8835d',true);
          line([[px+s*.56,py+2],[px+s*.56,py+5]],'#6b7063',1.5);
        }
        for(let i=0;i<5;i++)cottage(bx-29+i*6,by-11+Math.sin(i)*3,5+rand()*3);
      }
    }
    island(113,73,92,50,1.25);island(603,57,98,44,4.1);
    island(608,250,119,45,3.42);island(123,264,91,48,2.46);
    island(350,-18,54,25,1.09,false);island(771,143,40,21,5.1,false);
    island(-11,370,94,38,4.34,false);island(444,396,73,20,3.4,false);
    island(366,188,18,8,2.2,false);island(393,180,9,4,1.1,false);
    const anchors=pins.map(([x,y])=>[x*width,y*height]);
    function course(a,b,active) {
      const [x,y]=anchors[a],[x2,y2]=anchors[b];
      ctx.beginPath();ctx.moveTo(x,y);
      ctx.quadraticCurveTo((x+x2)/2+(y2-y)*.085,(y+y2)/2-(x2-x)*.085,x2,y2);
      ctx.setLineDash(active?[7,4]:[2,5]);ctx.strokeStyle=active?'#ad4d2d':'#6e928a';
      ctx.lineWidth=active?2.5:1.1;ctx.stroke();ctx.setLineDash([]);
    }
    for(let a=0;a<4;a++)for(let b=a+1;b<4;b++)course(a,b,false);
    if(selected!==state.port)course(state.port,selected,true);
    const [sx,sy]=anchors[state.port];const bx=sx-27,by=sy+12;
    line([[bx-10,by],[bx+10,by],[bx+6,by+4],[bx-7,by+4]],'#304f50',1,'#755d43',true);
    line([[bx,by-17],[bx,by-2]],'#344d49',1);
    line([[bx-1,by-16],[bx-2,by-2],[bx-9,by-3]],'#9b8670',.7,'#fff6d8',true);
    line([[bx+1,by-12],[bx+7,by-3],[bx+1,by-3]],'#9b8670',.7,'#dfb16d',true);
    for(let i=0;i<13000;i++)dot(rand()*width,rand()*height,.22+rand()*.48,rand()>.55?'rgba(67,83,65,.11)':'rgba(255,250,224,.23)');
    const cx=708,cy=338;
    for(let i=0;i<8;i++) {
      let a=i*PI/4-PI/2, len=i%2?11:17;
      line([[cx,cy],[cx+Math.cos(a-.65)*3.5,cy+Math.sin(a-.65)*3.5],[cx+Math.cos(a)*len,cy+Math.sin(a)*len]],null,0,'#3e625e',true);
      line([[cx,cy],[cx+Math.cos(a+.65)*3.5,cy+Math.sin(a+.65)*3.5],[cx+Math.cos(a)*len,cy+Math.sin(a)*len]],'#496963',.55,'#e6e1bc',true);
    }
    ctx.font='bold 10px Georgia';ctx.fillStyle='#365e58';ctx.textAlign='center';ctx.fillText('N',cx,cy-20);
  }
  return {paint,pins};
})();
