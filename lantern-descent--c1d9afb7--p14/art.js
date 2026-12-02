/* Original geological plate and mineral engravings, drawn in the browser. */
(function(){
'use strict';
const NS='http://www.w3.org/2000/svg';
function el(tag,at={},txt=''){const n=document.createElementNS(NS,tag);for(const [k,v] of Object.entries(at))n.setAttribute(k,v);if(txt)n.textContent=txt;return n;}
function strata(canvas,seed){
 const ctx=canvas.getContext('2d'),W=740,H=421,ratio=Math.min(2,window.devicePixelRatio||1);
 canvas.width=W*ratio;canvas.height=H*ratio;ctx.scale(ratio,ratio);
 const rng=Lantern.random(seed+'-section'), phase=rng()*6;
 const ridge=x=>56+10*Math.sin(x/90+.8)+6*Math.cos(x/34)-13*Math.exp(-((x-355)**2)/3000);
 const height=(x,i)=>ridge(x)+i*7.4+Math.min(i/7,1)*(14*Math.sin(x/112+i*.041+phase)+16*Math.sin(x/55-i*.055));
 function line(points,color,width=1){ctx.beginPath();points.forEach(([x,y],i)=>i?ctx.lineTo(x,y):ctx.moveTo(x,y));ctx.strokeStyle=color;ctx.lineWidth=width;ctx.stroke();}
 ctx.fillStyle='#b7c0a7';ctx.fillRect(0,0,W,H);
 ctx.fillStyle='#d6d5b5';ctx.beginPath();ctx.arc(625,26,12,0,Math.PI*2);ctx.fill();
 for(let i=0;i<3;i++){
   ctx.fillStyle=['#9fae99','#859785','#657d70'][i];ctx.beginPath();ctx.moveTo(0,H);
   for(let x=0;x<=W;x+=3)ctx.lineTo(x,40+7*i+8*Math.sin(x/(80-i*15)+i*2.5)+7*Math.cos(x/37+i));
   ctx.lineTo(W,H);ctx.fill();
 }
 for(let i=0;i<132;i++){const x=rng()*W,h=4+rng()*13,y=ridge(x)+2;
  if(Math.abs(x-355)<22)continue;ctx.strokeStyle='#273e37';ctx.lineWidth=1;ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(x,y-h);ctx.stroke();
  for(let j=1;j<=5;j++){const yy=y-h+j*h/6;ctx.fillStyle='#32493e';ctx.beginPath();ctx.moveTo(x,yy-h/4);ctx.lineTo(x-j*.72,yy);ctx.lineTo(x+j*.72,yy);ctx.fill();}
 }
 const palette=['#273a34','#283c35','#2c4037','#2a3c35','#30433a','#24372f','#2e4037','#293b32','#273931','#2c4038'];
 const profiles=[];
 for(let i=0;i<58;i++){const pts=[];for(let x=-4;x<=W+4;x+=4)pts.push([x,height(x,i)+(rng()-.5)*1.7]);profiles.push(pts);}
 for(let i=0;i<profiles.length-1;i++){
   const pts=profiles[i],next=profiles[i+1];
   ctx.beginPath();pts.forEach(([x,y],j)=>j?ctx.lineTo(x,y):ctx.moveTo(x,y));for(let j=next.length-1;j>=0;j--)ctx.lineTo(...next[j]);ctx.closePath();
   ctx.fillStyle=palette[i%palette.length];ctx.fill();
   if(i%7===0||i%7===1)line(pts,i%7===0?'#566454':'#374d3e',i%7===0?1.3:.8);
   for(let j=0;j<45;j++){
     const x=rng()*W,y=height(x,i)+rng()*5, mark=2+rng()*9;
     line([[x,y],[x+mark,y+Math.sin(x/75)*1.7-1]],i%3?'#415343':'#4c5b48',.5);
   }
 }
 // Shallow cuts and plate grain are geology, never route information.
 for(let i=0;i<4450;i++){const x=rng()*W,y=rng()*H;ctx.fillStyle=rng()>.5?'rgba(248,241,196,.10)':'rgba(5,17,13,.18)';ctx.fillRect(x,y,rng()*1.75+.3,.8);}
 const x=355,y=ridge(x);ctx.fillStyle='#25392f';ctx.fillRect(x-2,y-20,4,21);
 line([[x-15,y],[x-7,y-19],[x+9,y-19],[x+18,y]],'#263a30',3);line([[x-7,y-18],[x+11,y-3]],'#263a30',1.6);
 line([[x-11,y-20],[x+12,y-20]],'#263a30',3);
 for(let d=0;d<5;d++){let yy=87+d*68;line([[0,yy],[9,yy]],'#cad0b3',1.3);ctx.font='9px monospace';ctx.fillStyle='#c5c8aa';ctx.fillText(d===0?'0':String(d*20)+'m',13,yy+3);}
}
const gemShapes=[
 ['#d1c5a1',[[8,29,11,16,20,11,16,32],[17,31,21,8,28,5,30,14,25,32],[26,32,31,19,37,16,34,30]]],
 ['#ccad64',[[6,19,16,12,27,17,17,24],[6,19,17,24,17,33,7,28],[17,24,27,17,27,26,17,33],[20,10,29,5,38,10,30,16],[20,10,30,16,30,23,21,18],[30,16,38,10,38,18,30,23]]],
 ['#73aa87',[[5,29,9,20,15,15,21,17,25,10,32,12,36,21,38,28,30,33,15,34],[10,26,16,21,20,22,24,18,30,18,33,25,27,29,16,31],[16,26,22,23,26,21,29,24,23,27]]],
 ['#a99ab5',[[6,24,16,12,25,20,15,32],[16,12,22,14,30,21,25,20],[15,32,25,20,30,21,21,32],[20,15,28,5,38,15,29,23]]],
 ['#a9bdc1',[[6,28,9,16,14,13,17,16,16,32],[15,32,18,9,23,4,27,10,25,32],[25,31,29,17,35,13,37,19,32,32]]],
 ['#7599b8',[[5,27,8,18,15,13,20,17,18,28,10,32],[14,30,20,14,26,7,31,12,26,29],[25,31,29,20,36,16,38,21,34,30]]],
 ['#d68b70',[[5,26,12,19,20,21,17,31,9,32],[13,18,20,9,28,11,25,24,19,26],[23,27,28,16,35,14,39,23,32,31]]]
];
function gem(i){
 const svg=el('svg',{viewBox:'0 0 44 38','aria-hidden':'true'}),[fill,faces]=gemShapes[i];
 faces.forEach((a,j)=>{
  const points=[];for(let k=0;k<a.length;k+=2)points.push(a[k]+','+a[k+1]);
  svg.append(el('polygon',{points:points.join(' '),fill:j%3===2?'#e5ddc4':fill,stroke:'#34473a','stroke-width':1.15,'stroke-linejoin':'round'}));
  if(i!==1 && i!==2){svg.append(el('path',{d:'M'+(a[0]+3)+' '+(a[1]-1)+' L'+(a[2]+2)+' '+(a[3]+2),fill:'none',stroke:'#f4ecd4','stroke-width':1}));}
 });
 return svg;
}
window.Plate={strata,el,gem};
})();
