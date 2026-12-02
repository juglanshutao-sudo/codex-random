const PostMap = (()=>{
  const u=24, left=28,top=18;
  const X=x=>left+x*u,Y=y=>top+y*u;
  const line=(x,y,xx,yy,cls)=>'<line class="'+cls+'" x1="'+X(x)+'" y1="'+Y(y)+'" x2="'+X(xx)+'" y2="'+Y(yy)+'"/>';
  const rect=(x,y,w,h,fill)=>'<rect x="'+X(x)+'" y="'+Y(y)+'" width="'+w*u+'" height="'+h*u+'" fill="'+fill+'"/>';
  function chart(c,frames,id,preview=null){
    const width=X(c.cols)+19,height=Y(c.rows)+24;
    const inside=(x,y)=>c.roads.some(([a,b,d,e])=>x>=a&&x<d&&y>=b&&y<e);
    let base='',grid='',border='',labels='',gates='',trail='';
    for(const [a,b,d,e] of c.roads)base+=rect(a,b,d-a,e-b,'var(--road)');
    for(let x=0;x<=c.cols;x++){
      grid+=line(x,0,x,c.rows,'grid');
      if(x%2===0)labels+='<text class="axis" x="'+X(x)+'" y="'+(Y(c.rows)+16)+'">'+x+'</text>';
    }
    for(let y=0;y<=c.rows;y++){
      grid+=line(0,y,c.cols,y,'grid');
      if(y%2===0)labels+='<text class="axis" x="'+(left-14)+'" y="'+(Y(y)+3)+'">'+y+'</text>';
    }
    for(let x=0;x<c.cols;x++)for(let y=0;y<c.rows;y++){
      if(!inside(x,y))continue;
      if(!inside(x-1,y))border+=line(x,y,x,y+1,'edge');
      if(!inside(x+1,y))border+=line(x+1,y,x+1,y+1,'edge');
      if(!inside(x,y-1))border+=line(x,y,x+1,y,'edge');
      if(!inside(x,y+1))border+=line(x,y+1,x+1,y+1,'edge');
    }
    c.gates.forEach((g,i)=>{
      const vertical=g.axis===0,mid=(g.lo+g.hi)/2;
      const a=vertical?[g.at,g.lo]:[g.lo,g.at],b=vertical?[g.at,g.hi]:[g.hi,g.at];
      const x=X(vertical?g.at:mid),y=Y(vertical?mid:g.at);
      gates+=line(...a,...b,'gate');
      const angle=vertical?(g.dir>0?0:180):(g.dir>0?90:270);
      gates+='<g transform="translate('+x+' '+y+') rotate('+angle+')"><path d="M-6 -3H0V-6L7 0 0 6V3H-6Z" class="way"/></g>';
      const bx=X(a[0])+(vertical?0:-11),by=Y(a[1])+(vertical?-10:0),label=i===c.gates.length-1?'F':i+1;
      gates+='<circle class="badge" cx="'+bx+'" cy="'+by+'" r="8"/><text class="badgeText" x="'+bx+'" y="'+(by+3.4)+'">'+label+'</text>';
    });
    for(let i=1;i<frames.length;i++){
      const f=frames[i],last=frames[i-1];
      trail+=line(...last.p,...f.p,f.status==='crash'?'crashLine':'trail');
      if(f.status!=='crash')trail+='<circle class="point" cx="'+X(f.p[0])+'" cy="'+Y(f.p[1])+'" r="2.7"/>';
    }
    const last=frames.at(-1),[sx,sy]=c.start;
    const visible=last?.status==='crash'&&frames.length>1?frames.at(-2):last;
    let live='';
    if(visible) live='<circle class="car" cx="'+X(visible.p[0])+'" cy="'+Y(visible.p[1])+'" r="5.5"/>';
    if(preview&&last?.status==='running'){
      live+=line(...last.p,...preview,'preview')+'<circle class="candidate" cx="'+X(preview[0])+'" cy="'+Y(preview[1])+'" r="4"/>';
    }
    return '<svg xmlns="http://www.w3.org/2000/svg" class="map" role="img" aria-label="'+c.name+'邮路格图，横轴向右，纵轴向下" viewBox="0 0 '+width+' '+height+'"><defs><pattern id="hatch'+id+'" width="6" height="6" patternUnits="userSpaceOnUse"><path d="M-1 1L1 -1M0 6L6 0M5 7L7 5" class="hatch"/></pattern></defs>'+rect(0,0,c.cols,c.rows,'url(#hatch'+id+')')+base+grid+border+labels+gates+
      '<rect class="start" x="'+(X(sx)-7)+'" y="'+(Y(sy)-7)+'" width="14" height="14" rx="2"/>'+trail+live+'</svg>';
  }
  return {chart};
})();
