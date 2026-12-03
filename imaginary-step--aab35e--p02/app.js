"use strict";
const $=id=>document.getElementById(id);
const arms=["a","b"],checks=Array.from(document.querySelectorAll("[data-key]"));
const titles={square:["z × z","z × conj(z)"],absolute:["按实部选 ±z","abs(z)"],exponential:["exp(4z)","exp(4 Re(z))"],tilted:["z × z","z² + α(z−z̄)/2"],invisible:["z × z","z² + α(z−z̄)²"]};
const sup=n=>String(n).replace(/[-0-9]/g,s=>s==="-"?"⁻":"⁰¹²³⁴⁵⁶⁷⁸⁹"[Number(s)]);
const step=k=>"10"+sup(-k);
const fmt=(n,p=8)=>n===null?"未定义":n===0?"0":String(Number(n.toPrecision(p)));
function percent(value) {
  if (typeof value === "number" && Number.isFinite(100*value)) return fmt(100*value,5)+"%";
  const [mantissa, exponent] = (typeof value==="string" ? value : value.toExponential(4)).split("e");
  return Number(mantissa).toPrecision(5)+"e+"+(Number(exponent)+2)+"%";
}
const escape=s=>String(s).replaceAll("&","&amp;").replaceAll("<","&lt;").replaceAll(">","&gt;");
let data,errors=false;
function val(row,key){
  if(key==="t")return errors && row.truth!==null?0:row.truth;
  if(key==="c")return row[errors?"central_error_a":"central_a"];
  return row[(errors?"cs_error_":"cs_")+key];
}
function chart(){
  if(!data)return;
  const keys=checks.filter(c=>c.checked).map(c=>c.dataset.key);
  const rows=data.rows,box=$("chart"),W=Math.max(240,box.clientWidth),H=W<400?159:174;
  const L=57,R=14,T=12,B=32,w=W-L-R,h=H-T-B;
  const raw=keys.flatMap(key=>rows.map(r=>val(r,key))).filter(v=>v!==null);
  if(!raw.length){$("overlap").textContent="";box.innerHTML='<p class="empty">'+(errors && data.truth===null?"原点不可导，绝对误差未定义。":"请选择至少一条有定义的曲线。")+'</p>';return;}
  const pos=raw.filter(v=>v>0),log=errors&&pos.length>0;
  const floor=log?Math.floor(Math.log10(Math.min(...pos)))-1:0;
  const scale=Math.max(...raw.map(Math.abs))||1;
  const trans=v=>log?(v===0?floor:Math.log10(v)):v/scale;
  let lo=Math.min(...raw.map(trans)),hi=Math.max(...raw.map(trans));
  let pad=(hi-lo)*.09||.1;lo-=pad;hi+=pad;
  const y=n=>T+h*(1-(n-lo)/(hi-lo)),x=k=>L+(k-2)*w/28;
  const line=(x1,y1,x2,y2,stroke,dash="")=>'<line x1="'+x1+'" y1="'+y1+'" x2="'+x2+'" y2="'+y2+'" stroke="'+stroke+'" stroke-dasharray="'+dash+'"/>';
  const text=(a,b,t,anchor)=>'<text x="'+a+'" y="'+b+'" text-anchor="'+anchor+'" font-size="11" fill="#4f626a" font-family="ui-monospace,monospace">'+t+'</text>';
  let svg="";
  let ticks=[];
  if(log){
    if(raw.includes(0))ticks.push([floor,"0"]);
    const low=Math.ceil(Math.log10(Math.min(...pos))),high=Math.floor(Math.log10(Math.max(...pos)));
    for(let i=low;i<=high;i+=Math.max(1,Math.ceil((high-low+1)/4)))ticks.push([i,"10"+sup(i)]);
    if(ticks.length<2){const n=Math.max(...pos);ticks.push([trans(n),fmt(n,2)]);}
  }else{
    const min=Math.min(...raw),max=Math.max(...raw);
    const points=min===max?[min]:[min,min+(max-min)/2,max];
    ticks=points.map(n=>[trans(n),fmt(n,3)]);
  }
  for(const [n,label] of ticks)svg+=line(L,y(n),W-R,y(n),"#d7dfda")+text(L-4,y(n)+4,label,"end");
  for(const k of (W<400?[2,10,20,30]:[2,5,10,15,20,25,30]))svg+=text(x(k),H-13,step(k),"middle");
  const colors={a:"#006f73",b:"#aa4d27",c:"#365eaa",t:"#29373c"};
  for(const key of keys){
    const pts=rows.filter(r=>val(r,key)!==null).map(r=>x(r.k)+","+y(trans(val(r,key)))).join(" ");
    svg+='<polyline fill="none" stroke="'+colors[key]+'" stroke-width="'+({a:5,b:3,c:2.5,t:1.5}[key])+'" stroke-dasharray="'+({a:"",b:"",c:"8 5",t:"2 5"}[key])+'" points="'+pts+'"/>';
  }
  const k=Number($("k").value);
  const groups=[];
  const labels={a:"复步 A",b:"复步 B",c:"中心差分",t:"真值"};
  const selected=keys.map(key=>({key,v:val(rows[k-2],key)})).filter(d=>d.v!==null);
  selected.sort((u,v)=>u.v-v.v);
  for(const point of selected){
    const group=groups.at(-1);
    if(group && Math.abs(y(trans(point.v))-y(trans(group[0].v)))<1)group.push(point);
    else groups.push([point]);
  }
  const shared=groups.filter(g=>g.length>1).map(g=>g.map(d=>labels[d.key]).join("、")+(g.every(d=>d.v===g[0].v)?" 数值相同 = "+fmt(g[0].v):" 图上相距不足 1 像素"));
  $("overlap").textContent=shared.length?"当前 h 重叠："+shared.join("；")+"。":"当前 h 的可见曲线各自分开。";
  svg+=line(x(k),T,x(k),T+h,"#556b70","3 3");
  box.innerHTML='<svg role="img" aria-label="各方法对步长的扫描，点图选择步长" viewBox="0 0 '+W+' '+H+'">'+svg+'</svg>';
  box.firstChild.onclick=e=>{const b=e.currentTarget.getBoundingClientRect();$("k").value=Math.min(30,Math.max(2,Math.round(2+28*((e.clientX-b.left)*W/b.width-L)/w)));render();};
}
const causeText={conjugate_sign:"共轭翻转虚部",conjugate_pair:"共轭乘积的交叉项在代数上互反",opposite_terms_cancel:"本次两个非零乘积相加抵消",product_underflow:"非零因子乘积在当前精度下舍入为零",zero_linear_term:"两个实分量为零，乘积的虚部交叉项均为零",real_modulus:"模长只输出实数",real_projection:"实投影舍弃虚部"};
function diagnosis(n){
  const causes=n.causes.map(c=>causeText[c]||c).join("；");
  const t=n.terms;
  const proof=t?' 未舍入乘积 '+fmt(t.left_unrounded)+'、'+fmt(t.right_unrounded)+'，舍入后 '+fmt(t.left)+'、'+fmt(t.right)+'。':'';
  return (causes?' '+causes+'。':'')+proof;
}
function trace(arm,nodes){
  const i=nodes.findIndex(n=>n.lost), title=titles[data.case][arms.indexOf(arm)];
  return '<section class="trace"><h3><span class="badge '+arm+'">'+arm.toUpperCase()+'</span> '+title+'</h3><ol>'+nodes.map((n,j)=>
    '<li class="'+(j===i?"lost":"")+'"><code>'+j+' · '+escape(n.label)+'</code><code>Re '+fmt(n.re)+'　Im '+fmt(n.im)+'</code><p>'+
    (n.parents.length?'← '+n.parents.join("、")+'　':'')+n.note+diagnosis(n)+(j===i?' <em>首次虚部归零</em>':'')+'</p></li>').join("")+'</ol></section>';
}
function render(){
  if(!data)return;
  const k=Number($("k").value),r=data.rows[k-2];
  $("h").textContent=step(k);$("k").setAttribute("aria-valuetext","h = "+step(k));
  $("point").textContent=data.precision+" · x = "+fmt(data.x);
  for(const [i,a] of arms.entries()){
    $("f"+a).textContent=titles[data.case][i];$("r"+a).textContent=fmt(r["cs_"+a],10);
    $("e"+a).textContent="绝对误差 "+fmt(r["cs_error_"+a])+" · 相对 "+(data.relative_state==="defined"?percent(r["cs_relative_"+a]):data.relative_state==="zero_reference"?"真值为零":"无真导数");
  }
  $("truth").textContent=fmt(r.truth);$("cd").textContent=fmt(r.central_a)+" / "+fmt(r.central_b);
  let status=arms.flatMap(a=>data.stable[a].map(([l,u])=>"复步 "+a.toUpperCase()+" 在 h = "+step(l)+" 至 "+step(u)+" 的采样点稳定偏离真值。")).join(" ");
  if(r.truth===null)status="尖点的左右导数不同，实轴中心差分的对称斜率不能用作真导数。";
  if(!status)status=r.truth===0?"此点真导数为零，虚部归零本身不能判断程序有误。":"未检出至少三个连续采样点的稳定偏差。";
  if(data.relative_state==="defined"){
    const detected=arms.filter(a=>data.relative_stable[a].some(([l,u])=>k>=l&&k<=u));
    if(detected.length)status+=" 相对尺度在当前步长检出稳定偏差："+detected.map(a=>a.toUpperCase()).join("、")+"。";
  }
  if(errors && r.truth!==null && checks.some(c=>c.checked && data.rows.some(row=>val(row,c.dataset.key)>0)))status+=" 非零误差使用对数刻度。";
  $("summary").textContent=status;
  $("direction-box").hidden=!data.directional.length;
  const part=z=>fmt(z[0])+(z[1]<0?" − ":" + ")+fmt(Math.abs(z[1]))+"i";
  $("directions").innerHTML=data.directional.map(d=>"<tr><td>"+fmt(d.y)+"</td><td>"+part(d.dx)+"</td><td>"+part(d.di)+"</td><td>"+fmt(d.gap)+"</td></tr>").join("");
  $("traces").innerHTML=arms.map(a=>trace(a,r.traces[a])).join("");
  $("resolution").textContent=!r.dx_minus&&!r.dx_plus?"两个端点都舍入到 x":!r.dx_minus||!r.dx_plus?"一侧端点舍入到 x":"两端点可区分";
  $("endpoints").innerHTML=[["x − h",r.dx_minus,r.fminus_a,r.fminus_b],["x + h",r.dx_plus,r.fplus_a,r.fplus_b]].map(a=>'<tr><th>'+a[0]+'</th>'+a.slice(1).map(n=>'<td title="'+n+'">'+fmt(n,11)+'</td>').join("")+'</tr>').join("");
  chart();
}
function load(){
  const newCase=$("case").value;
  const extra=["tilted","invisible"].includes(newCase);
  $("alpha-box").hidden=!extra;
  try{const fresh=StepLab.run(newCase,$("x").valueAsNumber,$("precision").value,extra?$("alpha").valueAsNumber:1);
    data=fresh;$("issue").textContent="";$("download").disabled=false;
    for(const b of document.querySelectorAll("[data-x]"))b.setAttribute("aria-pressed",String(Number(b.dataset.x)===fresh.x_requested));
    render();
  }catch(e){$("issue").textContent=e.message+"。读数保留上次有效设置。";$("download").disabled=true;}
}
for(const id of ["case","precision"])$(id).onchange=load;
$("x").oninput=load;$("alpha").oninput=load;$("k").oninput=render;
for(const b of document.querySelectorAll("[data-x]"))b.onclick=()=>{$("x").value=b.dataset.x;load();};
for(const id of ["est","error"])$(id).onclick=()=>{errors=id==="error";$("est").setAttribute("aria-pressed",String(!errors));$("error").setAttribute("aria-pressed",String(errors));render();};
checks.forEach(c=>c.onchange=render);
$("download").onclick=()=>{const url=URL.createObjectURL(new Blob([StepLab.csv([data])],{type:"text/csv;charset=utf-8"}));const a=document.createElement("a");a.href=url;a.download=data.case+"-"+data.precision+".csv";a.click();setTimeout(()=>URL.revokeObjectURL(url),2000);};
window.addEventListener("resize",chart);load();
