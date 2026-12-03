"use strict";
const el = (id) => document.getElementById(id);
const tau = Math.PI * 2;
const rad = (angle) => angle * Math.PI / 180;
const floor = 0.08;
const n = 256;

function normalSamples() {
  let seed = 73100;
  const uniform = () => {
    seed = (Math.imul(1664525,seed) + 1013904223) >>> 0;
    return (seed + .5) / 4294967296;
  };
  return Array.from({length:n}, () => Array.from({length:3}, () =>
    Math.sqrt(-2*Math.log(uniform())) * Math.cos(tau*uniform())));
}
const normals = normalSamples();

function response(angles, weights, k) {
  let re = 0, im = 0;
  angles.forEach((p,j) => {
    re += weights[j]*Math.cos(k*p);
    im += weights[j]*Math.sin(k*p);
  });
  return {re, im, g:Math.hypot(re,im)};
}

function read(angles, weights, k, sigma) {
  let re = 0, im = 0;
  for(let t=0;t<n;t++){
    const theta = tau*t/n;
    const x = 2.2*Math.cos(2*theta+.13) + .9*Math.sin(5*theta-.7);
    const y = 1.3*Math.sin(3*theta+.7) + 1.8*Math.cos(8*theta-.4);
    let weighted = 0;
    angles.forEach((p,j) => {
      const raw = Math.cos(k*(theta+p)+.4) + x*Math.cos(p) + y*Math.sin(p) + sigma*normals[t][j];
      weighted += weights[j]*raw;
    });
    re += weighted*Math.cos(k*theta)*2/n;
    im -= weighted*Math.sin(k*theta)*2/n;
  }
  return {re,im};
}

function polar(angles,k) {
  const canvas = el("polar"), box = canvas.getBoundingClientRect();
  const ratio = window.devicePixelRatio || 1;
  canvas.width = Math.round(box.width*ratio);
  canvas.height = Math.round(box.height*ratio);
  const ctx = canvas.getContext("2d");
  ctx.scale(ratio,ratio);
  const cx = box.width/2, cy = box.height/2, r = Math.min(box.width*.29,box.height*.31);
  function line(points,color,width=1,dash=[]){
    ctx.beginPath(); ctx.strokeStyle=color;ctx.lineWidth=width;ctx.setLineDash(dash);
    points.forEach(([x,y],i)=>i?ctx.lineTo(x,y):ctx.moveTo(x,y));ctx.stroke();ctx.setLineDash([]);
  }
  function point(p,rr){return [cx+rr*Math.cos(p),cy-rr*Math.sin(p)];}
  for(let i=0;i<72;i++){
    const p = tau*i/72;
    line([point(p,r*1.26),point(p,r*(i%6 ? 1.30:1.35))],"#a3ae99");
  }
  line([[cx-r*1.58,cy],[cx+r*1.58,cy]],"#adb8a3",1,[3,4]);
  line([[cx,cy-r*1.49],[cx,cy+r*1.49]],"#adb8a3",1,[3,4]);
  for(const rr of [.69,1,1.22]){
    ctx.beginPath();ctx.arc(cx,cy,r*rr,0,tau);ctx.strokeStyle="#a6b29c";ctx.stroke();
  }
  const profile = Array.from({length:401},(_,i) => {
    const p = tau*i/400;return point(p,r*(1+.17*Math.cos(k*p+.4)));
  });
  line(profile,"#a94222",2.7);ctx.beginPath();ctx.arc(cx,cy,2.5,0,tau);ctx.fillStyle="#233d2e";ctx.fill();
  ctx.font="bold 12px ui-monospace,monospace";
  angles.forEach((p,i)=>{
    const [x,y]=point(p,r*1.31),[tx,ty]=point(p,r*1.53);
    line([point(p,r*1.12),point(p,r*1.48)],"#253f31",2);
    ctx.fillStyle="#253f31";ctx.beginPath();ctx.arc(x,y,3.5,0,tau);ctx.fill();
    ctx.textAlign=Math.cos(p)>.25?"left":Math.cos(p)<-.25?"right":"center";
    ctx.textBaseline="middle";ctx.fillText("ABC"[i]+" "+Math.round(p*180/Math.PI)+"°",tx,ty);
  });
}

const spectrum=el("spectrum");
for(let order=1;order<=12;order++) {
  const button=document.createElement("button");
  button.innerHTML='<span class="bar"></span><span class="order">'+order+'</span>';
  button.addEventListener("click",()=>{el("k").value=order;update();});
  spectrum.appendChild(button);
}

function update(){
  const a=+el("a").value,b=+el("b").value,k=+el("k").value,sigma=+el("noise").value;
  const angles=[0,rad(a),rad(b)];
  const w=[Math.sin(angles[2]-angles[1]),-Math.sin(angles[2]),Math.sin(angles[1])];
  const norm=Math.hypot(...w);const weights=w.map(x=>x/norm);
  const h=response(angles,weights,k);
  [...spectrum.children].forEach((btn,j)=>{
    const gain=response(angles,weights,j+1).g;
    btn.firstElementChild.style.setProperty("--gain",gain/1.8);
    btn.setAttribute("aria-pressed",j+1===k);
    btn.setAttribute("aria-label",(j+1)+" 阶，增益 "+gain.toFixed(3));
    btn.title=btn.getAttribute("aria-label");
  });
  for(const button of el("presets").children){
    button.setAttribute("aria-pressed",+button.dataset.a===a && +button.dataset.b===b);
  }
  el("ao").textContent=a+"°";el("bo").textContent=b+"°";
  el("ko").textContent=k;el("no").textContent=sigma.toFixed(2)+" µm";
  const blind = h.g < 1e-10, weak = !blind && h.g<floor;
  const z=read(angles,weights,k,sigma);
  el("gain").textContent=h.g.toFixed(3);
  el("inverse").textContent=blind?"∞":(1/h.g).toFixed(2);
  el("amp").textContent=blind||weak?"—":(Math.hypot(z.re,z.im)/h.g).toFixed(3);
  el("verdict").textContent="第 "+k+" 阶 · "+(blind?"盲阶":weak?"近盲，拒报":"可恢复");
  let reason;
  if (blind) reason=k===1?"一次形状谐波与同步平移具有相同投影。":"这一阶的形状信号被消平移的权重同时抵消。";
  else if(weak) reason="增益低于 0.08；噪声经反演将放大 "+(1/h.g).toFixed(1)+" 倍。";
  else {
    const recoveredRe=(z.re*h.re+z.im*h.im)/(h.g*h.g);
    const recoveredIm=(z.im*h.re-z.re*h.im)/(h.g*h.g);
    const error=Math.hypot(recoveredRe-Math.cos(.4),recoveredIm-Math.sin(.4));
    reason="真值振幅 1.000 µm，复系数误差 "+error.toFixed(4)+" µm。";
  }
  el("reason").textContent=reason;
  el("uncertainty").textContent=blind?"零增益使有限精度的形状反演无解。":
    "本次噪声设定下，"+(weak?"若强制反演，":"")+"复系数噪声的理论 RMS 为 "+(2*sigma/Math.sqrt(n)/h.g).toFixed(4)+" µm。";
  polar(angles,k);
}
for(const input of document.querySelectorAll("input"))input.addEventListener("input",update);
for(const button of el("presets").children)button.addEventListener("click",()=>{
  el("a").value=button.dataset.a;el("b").value=button.dataset.b;update();
});
new ResizeObserver(update).observe(el("polar"));
update();
