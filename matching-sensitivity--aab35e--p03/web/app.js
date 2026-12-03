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
    stat("保全班次的最少改派",r.cost===null?"不可达":r.cost+" 条"));
  const w=$("witness");w.replaceChildren();
  if(r.path.length){
    w.append(element("h3","最短交替路径")); const list=element("ol");
    r.path.forEach(([l,q],k)=>{const li=element("li");li.append(element("span",k%2?"退出":"接入","tag"+(k%2?" leave":"")),element("span",graph.left[l]+" → "+graph.right[q]));list.append(li);});
    w.append(list,element("p","改派条数含本次撤销的原指派。","note"));
  }else if(r.cover){
    const c=r.cover;
    w.append(element("h3","最小顶点覆盖证书"),element("p","员工："+(c.left.map(l=>graph.left[l]).join("、")||"无")+"。岗位："+(c.right.map(q=>graph.right[q]).join("、")||"无")+"。","note"),element("p","每条剩余资格至少碰到上述一端，每端最多占用一次，因此至多覆盖 "+r.size+" 岗。","note"));
  }else w.append(element("h3","原指派即证书"),element("p","该资格原先未被使用，所有原指派仍然有效。","note"));
}
async function reload(reset){
  const token=++revision, name=$("family").value, k=$("added").value;
  if(reset){selected="0,0";after=false;}
  $("added").disabled=name==="spare";$("count").textContent=name==="spare"?"固定样例":k+" / 30";
  try{const resp=await fetch("/api?family="+encodeURIComponent(name)+"&added="+k);
    if(!resp.ok)throw Error("接口失败");const next=await resp.json();
    if(token!==revision)return;graph=next;draw();
  }catch(e){if(token===revision)$("decision").textContent="读取失败，请重新选择样例或刷新页面。";}
}
$("before").onclick=()=>{if(graph){after=false;draw();}};
$("after").onclick=()=>{if(graph){after=true;draw();}};
$("added").oninput=()=>reload(false);$("family").onchange=()=>reload(true);reload(true);
