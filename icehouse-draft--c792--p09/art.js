// Original two-dimensional drawings. The chart and ice are decorative layers;
// all coordinates, point values and cargo labels have native-button equivalents.
const colors = [
  ['#d2e8ec','#9ccad8','#719dac','#567c8c','#35586c'],
  ['#c9e8d9','#9bceba','#669f96','#507e77','#315e55'],
  ['#f3d4c3','#e1b39c','#bf8d79','#9b7065','#79574f']
];
function polygon(c, ps, fill, stroke) {
  c.beginPath(); ps.forEach(([x,y],i)=>i?c.lineTo(x,y):c.moveTo(x,y)); c.closePath();
  if(fill){c.fillStyle=fill;c.fill()} if(stroke){c.strokeStyle=stroke;c.stroke()}
}
function line(c,ps,color,width=1){
  c.strokeStyle=color;c.lineWidth=width;c.beginPath();ps.forEach(([x,y],i)=>i?c.lineTo(x,y):c.moveTo(x,y));c.stroke();
}
function random(n) {
  let s=n>>>0;return ()=>((s=Math.imul(s,1664525)+1013904223>>>0)/4294967296);
}
function ctx(canvas,w,h){
  const rect=canvas.getBoundingClientRect(), d=Math.min(2,window.devicePixelRatio||1);
  canvas.width=Math.max(1,Math.round(rect.width*d));canvas.height=Math.max(1,Math.round(rect.height*d));
  const c=canvas.getContext('2d'); c.scale(canvas.width/w,canvas.height/h);return c;
}
export function block(canvas,type,id) {
  const c=ctx(canvas,80,78), pal=colors[type],r=random(id*41+893);
  const n=()=>Math.round(r()*4)-2;
  const top=[[4+n(),12+n()],[16+n(),3+n()],[61+n(),3+n()],[75+n(),10+n()],[76+n(),51+n()],[66+n(),60+n()],[10+n(),61+n()],[3+n(),53+n()]];
  const low=top.map(([x,y])=>[x,y+10]);
  polygon(c,low,pal[3]);polygon(c,[top[4],top[5],low[5],low[4]],pal[2]);
  polygon(c,[top[5],top[6],low[6],low[5]],pal[2]);polygon(c,[top[6],top[7],low[7],low[6]],pal[3]);
  polygon(c,top,pal[0]);c.save();c.clip();
  polygon(c,[top[0],top[1],top[2],[43,8],[12,18]],'#ffffff66');
  polygon(c,[top[4],top[5],top[6],[24,55],[61,52],[69,45]],pal[1]);
  const start=15+r()*8;line(c,[[start,3],[start+3,8],[start-1,11],[start+5,15]],pal[1],.8);
  line(c,[[start+3,8],[start+9,9]],pal[1],.8);
  for(let k=0;k<36;k++) {const x=4+r()*70,y=4+r()*53;c.fillStyle=r()<.5?'#fff7':pal[1];c.fillRect(x,y,r()*1.4+.4,.6)}
  c.restore();
  for(let k=13;k<65;k+=4+r()*4) line(c,[[k,62],[k-1,66+r()*3]],pal[3],.6);
}
export function sea(canvas){
  const c=ctx(canvas,650,515);
  c.fillStyle='#173b43';c.fillRect(0,0,650,515);
  const wave=(x,y)=>Math.sin(x/71+Math.sin(y/94))+Math.cos(y/53-x/156)+.42*Math.sin((x+y)/46)+.3*Math.cos(x/36-y/57);
  const N=7;
  for(let level=-2.7;level<=2.8;level+=.14) {
    c.strokeStyle='rgba(148,200,185,.15)';c.lineWidth=.73;c.beginPath();
    for(let y=0;y<515;y+=N)for(let x=0;x<650;x+=N){
      const ps=[[x,y],[x+N,y],[x+N,y+N],[x,y+N]], f=ps.map(p=>wave(...p));
      const crosses=[];
      for(let k=0;k<4;k++){const j=(k+1)%4;if((f[k]<level)!==(f[j]<level)){const t=(level-f[k])/(f[j]-f[k]);crosses.push([ps[k][0]+(ps[j][0]-ps[k][0])*t,ps[k][1]+(ps[j][1]-ps[k][1])*t])}}
      for(let k=0;k+1<crosses.length;k+=2){c.moveTo(...crosses[k]);c.lineTo(...crosses[k+1])}
    }
    c.stroke();
  }
  const r=random(492);
  for(let i=0;i<340;i++){c.fillStyle='#e1f0c92c';c.fillRect(r()*650,r()*515,1,1);}
}
export function coast(canvas) {
  const c=ctx(canvas,720,155), r=random(34);
  const ridge=[[0,130],[60,108],[113,109],[158,82],[194,97],[254,47],[268,49],[291,26],[307,34],[333,53],[351,39],[401,75],[470,38],[486,47],[515,13],[534,27],[557,44],[573,40],[612,65],[651,50],[674,67],[720,68]];
  c.fillStyle='#d7804e';c.beginPath();c.arc(414,43,28,0,Math.PI*2);c.fill();
  for(let i=0;i<6;i++) line(c,[[382,50+i*3.8],[449,50+i*3.8]],'#eceadc',.8);
  polygon(c,[...ridge,[720,136],[0,136]],'#92aaa2');
  const facet=[[158,82,145,110,177,98],[255,47,222,98,264,66],[291,26,266,78,309,48],[352,39,332,80,364,56],[470,38,434,85,475,58],[515,13,472,88,526,39],[573,40,558,66,586,61],[651,50,617,91,663,70]];
  for(const [x,y,a,b,d,e] of facet)polygon(c,[[x,y],[a,b],[d,e]],'#dce1d4');
  for(let i=1;i<ridge.length-1;i++){
    const [x,y]=ridge[i];for(let j=1;j<8;j++){
      const off=r()*14;line(c,[[x+off,y+3+j*2],[x+off-11-r()*9,y+15+j*2],[x+off-21,y+23+j*2]],'#496c6760',.8);
    }
  }
  const mid=[[0,134],[54,119],[95,121],[144,110],[192,117],[226,105],[252,111],[315,88],[367,99],[412,86],[442,91],[500,67],[528,74],[568,66],[613,87],[672,77],[720,85],[720,142],[0,142]];
  polygon(c,mid,'#567d74');
  polygon(c,[[0,142],[90,132],[192,136],[270,120],[300,122],[374,107],[424,113],[458,103],[480,105],[522,96],[559,103],[624,88],[656,95],[701,87],[720,90],[720,151],[0,151]],'#2f5957');
  const yshore=x=>131-20*Math.sin((x-200)/370);
  for(let i=0;i<115;i++){
    const x=247+r()*472,y=yshore(x)+r()*9,h=4+r()*17;
    polygon(c,[[x,y-h],[x-1,y-h*.63],[x-2,y-h*.66],[x-1,y-h*.56],[x-h*.25,y-2],[x+h*.21,y-2],[x+1,y-h*.5]],'#2f5957');
  }
  polygon(c,[[0,143],[131,136],[212,137],[279,128],[319,130],[368,120],[433,117],[492,110],[562,115],[626,107],[720,108],[720,155],[0,155]],'#bad0c3');
  for(let i=0;i<140;i++) {
    const x=r()*720,y=111+r()*44;
    if(y<141-x*.047)continue;
    line(c,[[x,y],[x+4+r()*25,y]],i%5?'#e5e8d777':'#40686299',.8);
  }
  // A small harbor light provides a familiar scale within the panorama.
  polygon(c,[[565,103],[569,78],[576,78],[579,103]],'#f1edda');
  polygon(c,[[572,78],[576,78],[579,103],[575,103]],'#baa995');
  polygon(c,[[568,75],[577,75],[577,79],[568,79]],'#d98149');
  polygon(c,[[567,75],[572,69],[578,75]],'#234949');
  line(c,[[572,69],[572,65]],'#234949');
  polygon(c,[[552,104],[560,97],[567,104]],'#233f3e');c.fillStyle='#e6d9bc';c.fillRect(554,104,11,4);
}
