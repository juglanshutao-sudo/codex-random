// A terrain model drawn in oblique projection. The profile, contour cuts,
// evaporite seams and stipple marks are constructed locally for each plate.
'use strict';
function drawPlate(canvas, zone) {
  const w=canvas.clientWidth,h=canvas.clientHeight;
  if(!w || !h) return;
  const d=Math.min(window.devicePixelRatio||1,2);
  canvas.width=Math.round(w*d); canvas.height=Math.round(h*d);
  const c=canvas.getContext('2d'); c.scale(d,d);
  const scale=Math.min(w/580,h/268);
  c.translate(w/2,h/2+3*scale);
  c.scale(scale,scale);
  const color=[
    ['#eaf0d6','#96b6a0','#427971','#b0c8ad','#53867e','#275c5a'],
    ['#f6ddba','#ce9c85','#986356','#dcb99c','#b28772','#825648'],
    ['#e6dfd4','#afb0bd','#74768c','#c5c2c3','#9496a7','#5f657d']
  ][zone];
  const elevation=(x,y)=>{
    const ridge=Math.max(0,1-Math.abs(y-.52-.22*Math.sin(4*x+zone))*(2.2+zone*.4));
    const main=(.44+.56*Math.sin(Math.PI*x))*(25+13*zone)*ridge;
    const ripples=3*Math.cos(x*13+y*6)+2.4*Math.sin(y*15-x*7)+1.7*Math.cos(x*19+y*9);
    return 13+main+ripples+(zone===1?Math.floor(main/6)*2:0)+(zone===2 && x+y>.98?10:0);
  };
  const proj=(x,y,z)=>[(x-.5)*275+(y-.5)*140,(x-.5)*59-(y-.5)*94-z+1];
  const pt=(x,y)=>proj(x,y,elevation(x,y));
  function path(vertices,fill,stroke,width=1) {
    c.beginPath();vertices.forEach(([x,y],i)=>i?c.lineTo(x,y):c.moveTo(x,y));
    if(fill) {c.closePath();c.fillStyle=fill;c.fill();}
    if(stroke){c.strokeStyle=stroke;c.lineWidth=width;c.stroke();}
  }
  c.lineCap='round'; c.lineJoin='round';
  const grid='#7e9e90';c.globalAlpha=.18;
  for(let i=-2;i<=6;i++){const v=i/4;path([proj(v,-.5,-45),proj(v,1.5,-45)],null,grid,.65);path([proj(-.5,v,-45),proj(1.5,v,-45)],null,grid,.65);}
  c.globalAlpha=1;
  const n=34;
  let rand=123987+zone*817;
  const random=()=>((rand=(Math.imul(rand,1664525)+1013904223)>>>0)/4294967296);
  // Two exposed faces, divided along continuous wavy mineral seams.
  for (let side=0;side<2;side++) {
    const xy=t=>side?[1,t]:[t,0];
    const surface=(t,v)=>{const [x,y]=xy(t),z=elevation(x,y);return proj(x,y,z*(1-v)-44*v+Math.sin(t*15+.6*side+v*6)*2*Math.sin(v*Math.PI));};
    const line=v=>Array.from({length:n+1},(_,i)=>surface(i/n,v));
    for(const [lo,hi,idx] of [[0,.16,1],[.16,.32,3],[.32,.39,5],[.39,.61,4],[.61,.72,1],[.72,1,2]]) {
      path([...line(lo),...line(hi).reverse()],color[idx],color[5],.55);
    }
    for(let i=0;i<400;i++){
      const [x,y]=surface(random(),random());
      c.fillStyle=i%4?'#355752':'#fff4cf';c.globalAlpha=.3;c.fillRect(x,y,random()*2+.3,.65);
    }
    c.globalAlpha=1;
  }
  const edge=(f)=>Array.from({length:n+1},(_,i)=>pt(...f(i/n)));
  path([...edge(t=>[t,0]),...edge(t=>[1,t]),...edge(t=>[1-t,1]),...edge(t=>[0,1-t])],color[0],color[5],1.2);
  for(let j=n-1;j>=0;j--) for(let i=0;i<n;i++){
    const x=i/n,y=j/n,vertices=[[x,y],[x+1/n,y],[x+1/n,y+1/n],[x,y+1/n]];
    const heights=vertices.map(a=>elevation(...a));
    c.globalAlpha=Math.max(0,Math.min(.36,.1+(heights[0]-heights[1])*.029+(heights[3]-heights[0])*.03));
    path(vertices.map(a=>pt(...a)),color[2]); c.globalAlpha=1;
    for(let level=8;level<100;level+=3){
      const cross=[];
      for(let k=0;k<4;k++){const l=(k+1)%4,a=heights[k],b=heights[l];if((a<level)===(b<level))continue;
        const f=(level-a)/(b-a);cross.push(proj(vertices[k][0]+f*(vertices[l][0]-vertices[k][0]),vertices[k][1]+f*(vertices[l][1]-vertices[k][1]),level));}
      for(let k=1;k<cross.length;k+=2) path([cross[k-1],cross[k]],null,color[2],level%2?.73:1.05);
    }
  }
  for(let i=0;i<950;i++){const [x,y]=pt(random(),random());c.fillStyle=color[5];c.globalAlpha=.3;c.fillRect(x,y,.6,.5);}c.globalAlpha=1;
  const pin=pt(.58,.43);
  path([pin,[pin[0],pin[1]-24]],null,'#243f3b',1.3);
  path([[pin[0]+.6,pin[1]-24],[pin[0]+13,pin[1]-21],[pin[0]+.6,pin[1]-16]],'#bc532c','#753b28',.6);
}
