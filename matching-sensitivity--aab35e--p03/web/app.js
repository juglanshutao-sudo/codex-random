"use strict";
const $ = id => document.getElementById(id);
let graph, selected = "0,0", after = false, revision = 0;
function element(tag,text,cls) {
  const e = document.createElement(tag);
  if (text !== undefined) e.textContent = text;
  if (cls) e.className = cls;
  return e;
}
function draw() {
  const choices = new Map(graph.deletions.map(r => [r.edge.join(","),r]));
  if (!choices.has(selected)) selected = graph.baseline[0].join(",");
  const r = choices.get(selected);
  const taken = new Set((after?r.matching:graph.baseline).map(e=>e.join(",")));
  $("before").setAttribute("aria-pressed",String(!after));
  $("after").setAttribute("aria-pressed",String(after));
  $("size").textContent = graph.size+" 岗";
  $("critical").textContent = graph.deletions.filter(x=>x.loss).length+" / "+choices.size;
  const original=new Map(graph.baseline);
  $("rescued").textContent = graph.deletions.filter(x=>original.get(x.edge[0])===x.edge[1] && x.cost!==null).length+" / "+graph.size;
  const topology=$("family").value;
  $("contrast").hidden=!["ring","pairs"].includes(topology);
  for(const kind of ["ring","pairs"]) $(kind+"-row").classList.toggle("current-row",topology===kind);
  const panel=$("paired"), c=graph.cohort;
  panel.hidden=!c;
  if(c){
    const stat=element("p","可改派原岗从 "+c.reroutable_before+" / "+c.baseline_n+" 增到 "+c.reroutable_after+" / "+c.baseline_n+"。");
    const continuing=element("p","原可改派的 "+c.continuing_n+" 人：平均成本 "+(c.continuing_cost_before/c.continuing_n)+" → "+(c.continuing_cost_after/c.continuing_n)+" 人。");
    const joined=element("p","新可改派的 "+c.new_n+" 人：平均成本 "+(c.new_cost_after/c.new_n)+" 人。");
    panel.replaceChildren(element("h2","同一班次加一条资格"),stat,continuing,joined);
  }
  const t = element("table"), h = element("tr");
  h.append(element("th","员工"));
  for (const j of graph.right) h.append(element("th",j));
  t.createTHead().append(h);
  const body=t.createTBody();
  graph.left.forEach((worker,i)=>{
    const row=body.insertRow(), th=element("th",worker); th.scope="row"; row.append(th);
    graph.right.forEach((job,j)=>{
      const td=row.insertCell(), key=[i,j].join(",");
      if (!choices.has(key)) {td.append(element("span","·","nil"));return;}
      const sel=key===selected, state=sel&&after?"removed":taken.has(key)?"live":"eligible";
      const button=element("button",undefined,"cell"+(sel?" selected":""));
      button.dataset.edge=key;button.title=worker+" → "+job;
      button.setAttribute("aria-label",worker+" × "+job+"，"+(taken.has(key)?"当前指派":"其他资格")+"，选择撤销");
      button.setAttribute("aria-pressed",String(sel));
      const icon=element("span",state==="removed"?"×":undefined,"icon "+state);
      icon.setAttribute("aria-hidden","true");button.append(icon);
      button.onclick=()=>{
        selected=key;after=true;draw();
        if(matchMedia("(max-width:760px)").matches) $("certificate").focus();
        else document.querySelector('[data-edge="'+key+'"]').focus();
      };
      td.append(button);
    });
  });
  $("grid").replaceChildren(t);
  const [i,j]=r.edge;
  $("ref").textContent="L"+String(i+1).padStart(2,"0")+" / R"+String(j+1).padStart(2,"0");
  const verdict=r.loss?"缺少一岗 · 无人可接":r.cost?"可完成交接 · 班次保全":"原班可继续";
  function stat(label,value){const d=element("div",undefined,"stat");d.append(element("span",label),element("b",value));return d;}
  $("decision").replaceChildren(element("h2",graph.left[i]+" × "+graph.right[j]),
    element("p",verdict,"verdict"+(r.loss?" danger":"")),stat("可覆盖岗位",graph.size+" → "+r.size),
    stat("须退出原岗的员工",r.cost===null?"无法保全班次":r.cost+" 人"));
  const w=$("witness");w.replaceChildren();
  if(r.path.length){
    const next = new Map(r.matching);
    const moves=element("ul",undefined,"moves");
    for(const [l,oldJob] of graph.baseline){
      if(next.get(l)!==oldJob) moves.append(element("li",graph.left[l]+"："+graph.right[oldJob]+" → "+(next.has(l)?graph.right[next.get(l)]:"候补")));
    }
    for(const [l,newJob] of r.matching){
      if(!original.has(l)) moves.append(element("li",graph.left[l]+"：候补 → "+graph.right[newJob]+"（接班）"));
    }
    w.append(element("h3","员工去向"),moves);
    const proof=element("details",undefined,"proof");
    proof.append(element("summary","查看最短交替路径（"+r.path.length+" 条资格边）"));
    const list=element("ol");
    r.path.forEach(([l,q],k)=>{const li=element("li");li.append(element("span",k%2?"退出":"接入","tag"+(k%2?" leave":"")),element("span",graph.left[l]+" → "+graph.right[q]));list.append(li);});
    proof.append(list,element("p","路径从撤销后的班次起算。退出原岗的人数另含本次被撤销的原指派，候补接班者不计入。","note")); w.append(proof);
  }else if(r.cover){
    const c=r.cover;
    w.append(element("h3","最小顶点覆盖证书"),element("p","员工："+(c.left.map(l=>graph.left[l]).join("、")||"无")+"。岗位："+(c.right.map(q=>graph.right[q]).join("、")||"无")+"。","note"),element("p","每条剩余资格至少碰到上述一端，每端最多占用一次，因此至多覆盖 "+r.size+" 岗。","note"));
  }else w.append(element("h3","原指派即证书"),element("p","该资格原先未被使用，所有原指派仍然有效。","note"));
}
async function reload(reset){
  const token=++revision, name=$("family").value, k=$("added").value;
  if(reset){selected="0,0";after=false;}
  const fixed = ["spare","ring","pairs"].includes(name) || name.startsWith("cohort-");
  $("added").disabled=fixed;$("count").textContent=fixed?"固定样例":k+" / 30";
  try{const resp=await fetch("/api?family="+encodeURIComponent(name)+"&added="+k);
    if(!resp.ok)throw Error("接口失败");const next=await resp.json();
    if(token!==revision)return;graph=next;draw();
  }catch(e){if(token===revision)$("decision").textContent="读取失败，请重新选择样例或刷新页面。";}
}
$("before").onclick=()=>{if(graph){after=false;draw();}};
$("after").onclick=()=>{if(graph){after=true;draw();}};
$("added").oninput=()=>reload(false);$("family").onchange=()=>reload(true);reload(true);
