// Original field survey: terrain, contour bands and planted rows share one coordinate system.
import {CROPS} from './engine.mjs'
const parcels=[
  [[37,164],[218,91],[370,131],[185,222]],
  [[206,230],[392,138],[545,177],[369,280]],
  [[387,285],[564,186],[743,235],[551,308]]
]
export function drawLandscape(canvas,picks){
  const w=800,h=310,ratio=Math.min(devicePixelRatio||1,2)
  canvas.width=w*ratio;canvas.height=h*ratio
  const c=canvas.getContext('2d')
  c.scale(ratio,ratio)
  let seed=78123
  const random=()=>{seed=(Math.imul(1664525,seed)+1013904223)>>>0;return seed/2**32}
  const polygon=(pts,fill,stroke,width=1)=>{
    c.beginPath();pts.forEach(([x,y],i)=>i?c.lineTo(x,y):c.moveTo(x,y));c.closePath()
    if(fill){c.fillStyle=fill;c.fill()}
    if(stroke){c.strokeStyle=stroke;c.lineWidth=width;c.stroke()}
  }
  const path=(pts,col,width)=>{
    c.beginPath();pts.forEach(([x,y],i)=>i?c.lineTo(x,y):c.moveTo(x,y))
    c.strokeStyle=col;c.lineWidth=width;c.stroke()
  }
  const circle=(x,y,r,fill)=>{c.beginPath();c.arc(x,y,r,0,Math.PI*2);c.fillStyle=fill;c.fill()}
  c.fillStyle='#e9d9ad';c.fillRect(0,0,w,h)
  circle(599,45,26,'#c78b53')
  for(const [base,amp,wave,color] of [[67,19,0.014,'#bbbf96'],[84,20,0.012,'#959f76'],[105,17,0.015,'#738763']]){
    const pts=[[0,h]]
    for(let x=0;x<=w;x+=4)pts.push([x,base+amp*Math.sin(x*wave+base)])
    pts.push([w,h]);polygon(pts,color)
    c.save();c.clip()
    for(let y=0;y<155;y+=4){const pts=[];for(let x=0;x<=w;x+=8)pts.push([x,base+y+amp*Math.sin(x*wave+base+y*.016)]);path(pts,'#d3cfaa',0.65)}
    c.restore()
  }
  const meadow=[[0,121],[154,96],[251,83],[418,110],[562,124],[800,153],[800,310],[0,310]]
  polygon(meadow,'#c8c49c')
  c.save();c.clip()
  for(let i=0;i<1800;i++){const x=random()*w,y=90+random()*230;path([[x,y],[x+random()*4,y-1-random()*2]],'#9aa27c',.8)}
  c.restore()
  // Creek separating the planted strip from distant woods.
  const creek=(color,lineWidth,dy)=>{c.beginPath();c.moveTo(800,124+dy);c.bezierCurveTo(723,111+dy,661,118+dy,634,130+dy);c.bezierCurveTo(567,152+dy,684,155+dy,714,168+dy);c.bezierCurveTo(776,191+dy,729,196+dy,800,210+dy);c.strokeStyle=color;c.lineWidth=lineWidth;c.stroke()}
  creek('#728970',24,0);creek('#9fb5a4',19,0);creek('#cfdbc3',1,-4);creek('#d6ddc6',1,4)
  function tree(x,y,s){
    path([[x,y],[x+s*.19,y+s*.1]],'#81916e',2)
    polygon([[x,y-s*1.4],[x-s*.38,y-s*.35],[x-s*.22,y-s*.4],[x-s*.49,y],[x+s*.45,y],[x+s*.22,y-s*.42],[x+s*.35,y-s*.36]],'#425e47')
    path([[x,y-s*1.1],[x-s*.07,y]],'#718461',1)
  }
  for(let i=0;i<100;i++){const x=15+random()*765;tree(x,91+Math.sin(x*.018)*9+random()*12,4+random()*9)}
  // Barn and outbuildings above the middle fields.
  function barn(x,y,s){
    polygon([[x,y],[x+s*23,y+s*4],[x+s*23,y+s*13],[x,y+s*10]],'#b1a783','#3f4d39')
    polygon([[x+s*23,y+s*4],[x+s*29,y-s],[x+s*35,y+s*3],[x+s*35,y+s*12],[x+s*23,y+s*13]],'#d9caa0','#3f4d39')
    polygon([[x-s*2,y],[x+s*4,y-s*6],[x+s*30,y-s*2],[x+s*23,y+s*5]],'#714c37','#394b37')
    polygon([[x+s*26,y+s*7],[x+s*31,y+s*6],[x+s*31,y+s*12],[x+s*26,y+s*12]],'#46533c')
  }
  barn(474,107,1.1);barn(521,115,.62)
  for(let n=0;n<3;n++){
    const p=parcels[n],crop=picks[n],conf=CROPS[crop]
    polygon(p,conf.color,'#f0dcb1',4)
    c.save();c.clip()
    const interp=(a,b,t)=>[a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t]
    for(let i=0;i<33;i++){
      const t=i/32, a=interp(p[0],p[3],t),b=interp(p[1],p[2],t)
      path([a,b],'rgba(61,63,37,.66)',i%3===0?2.2:1)
      if(crop!=='fallow')for(let j=0;j<34;j++){
        const [x,y]=interp(a,b,j/33)
        if(crop==='bean')circle(x,y-1,1.3,'#d3c889')
        else path([[x,y],[x-1,y-(crop==='rye'?3.8:2.2)]],'#e4cc84',.9)
      }
    }
    c.restore()
    const [x,y]=interp(interp(p[0],p[1],.5),interp(p[3],p[2],.5),.5)
    circle(x,y,13,'#303e2f');circle(x,y,11.6,'#f3e6c9')
    c.fillStyle='#303e2f';c.font='bold 15px Georgia';c.textAlign='center';c.fillText(['A','B','C'][n],x,y+5)
  }
  for(let i=0;i<40;i++){const x=random()*137-12;tree(x,203+x*.48+random()*22,10+random()*15)}
  for(let i=0;i<15;i++){const x=723+random()*86;tree(x,246+(x-723)*.2+random()*13,8+random()*14)}
  for(let i=0;i<18000;i++){c.fillStyle=random()<.5?'rgba(255,253,220,.09)':'rgba(63,51,29,.07)';c.fillRect(random()*w,random()*h,1,1)}
}
