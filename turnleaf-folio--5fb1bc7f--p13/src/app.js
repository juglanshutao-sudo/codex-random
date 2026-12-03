(() => {
  const $=id=>document.getElementById(id), P=Press, F=Folio, escape=P.esc;
  let project=JSON.parse($("initial").textContent), index=Math.min(3,project.states.length-1), loc=[0,0], mode="line", solved;
  const drafts=new Map(), legacyKey="turnleaf-folio-project-v1";
  const route=location.pathname.replace(/\/index\.html$/i,"/");
  const key="turnleaf-folio/v2/"+encodeURIComponent(route)+"/"+$("initial").dataset.edition;
  let restored="",legacy=null;
  const draftKey=()=>mode==="line"?"line:"+index:"recipe";
  function restore(snap){
    F.validate(snap.project);project=snap.project;
    index=Number.isInteger(snap.index)?Math.max(0,Math.min(snap.index,project.states.length-1)):0;
    mode=snap.mode==="recipe"?"recipe":"line";loc=[0,0];drafts.clear();
    for(const [k,v] of Object.entries(snap.drafts||{})){
      if(typeof v==="string" && (k==="recipe" || /^line:\d+$/.test(k) && Number(k.slice(5))<project.states.length))drafts.set(k,v);
    }
  }
  function persist(){
    try {
      localStorage.setItem(key,JSON.stringify({project,index,mode,drafts:Object.fromEntries(drafts)}));
      $("legacy").hidden=true;
      return true;
    } catch {return false;}
  }
  try {
    const local=localStorage.getItem(key);
    if(local)restore(JSON.parse(local));
    else {
      const prior=localStorage.getItem(legacyKey);
      if(prior){
        legacy=JSON.parse(prior);F.validate(legacy.project);
        if(JSON.stringify(legacy.project)===JSON.stringify(project)){
          restore(legacy);restored=persist()?"已迁移与此版本相同的旧存档。":"旧存档已载入，请导出配方保存。";
        } else{
          $("legacyInfo").textContent="发现未记录所属网址的旧稿《"+legacy.project.title+"》。本页当前打开《"+project.title+"》。";
          $("legacy").hidden=false;
        }
      }
    }
  } catch {restored="本次使用内嵌原稿，本地存档无法读取。";}
  $("restoreLegacy").onclick=()=>{
    restore(legacy);const stored=persist();render();
    $("message").textContent=stored?"旧稿与读态已迁移到此工作台。":"旧稿已载入，请导出配方保存。";
  };
  function showEditor(){
    $("lineTab").classList.toggle("selected",mode==="line");$("recipeTab").classList.toggle("selected",mode==="recipe");
    $("editLabel").textContent=mode==="line"?"《"+project.states[index].name+"》每行一行诗，同一行用空格分隔字格。":"完整 JSON，可修改折翼窗口、折叠顺序、诗句与标题。窗口坐标按正版展开时计数。";
    $("editing").rows=mode==="line"?Math.max(3,project.rows):12;
    $("editing").value=drafts.get(draftKey())??(mode==="line"?project.states[index].lines.map(x=>x.join("  ")).join("\n"):JSON.stringify(project,null,2));
  }
  function trace(){
    document.querySelectorAll("#plate g[data-r]").forEach(g=>g.classList.toggle("picked",+g.dataset.r===loc[0] && +g.dataset.c===loc[1]));
    const [r,c]=loc, pane=solved.projections[index][r][c], reqs=solved.demands.get(pane.id), word=solved.ink[pane.id];
    $("detail").innerHTML='<div class="detail-row"><span class="quote">'+escape(word||"冲突")+'</span><span class="id">'+escape(pane.id)+'</span></div><p>读页第 '+(r+1)+' 行、第 '+(c+1)+' 列，从上往下依次查找。</p><div>'+pane.layers.map(w=>'<span class="layer">'+P.wingName[w.wing]+(w.cut?" · 穿窗":" · 显字")+'</span>').join("")+'</div><h3>共用此字面的读态</h3><p>'+reqs.map(q=>escape(q.state)+"「"+escape(q.word)+"」").join("　")+'</p>';
  }
  function render(){
    solved=F.solve(project);
    $("title").textContent=project.title;document.title=project.title+" · Turnleaf Folio";
    $("summary").innerHTML='<strong>'+project.states.length+' 种折态 · '+project.rows+' 行 × '+project.cols+' 列</strong>'+Object.keys(solved.ink).length+' 个已定字面'+(solved.conflicts.length?" · "+solved.conflicts.length+" 处冲突":" · 双面 A4");
    $("states").innerHTML=project.states.map((s,i)=>'<button class="st" data-i="'+i+'" aria-pressed="'+(i===index)+'"><span class="num">'+String(i+1).padStart(2,"0")+'</span><strong>'+escape(s.name)+'</strong><span class="order">'+escape(P.steps(s.folds))+'</span></button>').join("");
    $("plate").innerHTML=P.reading(project,index,true);$("plateIndex").textContent="PLATE   "+String(index+1).padStart(2,"0");
    $("problems").innerHTML=solved.conflicts.map(w=>'<div class="conflict"><b>'+escape(w.id)+'</b><small>'+[w.a,w.b].map(q=>'《'+escape(q.state)+'》第 '+q.row+' 行 '+q.col+' 列要求「'+escape(q.word)+'」').join("；")+'</small></div>').join("");
    $("printHost").innerHTML=solved.conflicts.length?"<p>字面冲突，无法生成可装配的印样。</p>":["front","back"].map(s=>"<section>"+P.sheet(project,s)+"</section>").join("");
    showEditor();trace();
  }
  $("states").onclick=e=>{
    const btn=e.target.closest("[data-i]");if(!btn)return;
    index=Number(btn.dataset.i);$("message").textContent="";persist();render();
    $("states").querySelector('[data-i="'+index+'"]').focus({preventScroll:true});
  };
  function pick(e){
    const g=e.target.closest("g[data-r]");if(!g)return;
    loc=[+g.dataset.r,+g.dataset.c];trace();
  }
  $("plate").onclick=pick;
  $("plate").onkeydown=e=>{if(["Enter"," "].includes(e.key)){e.preventDefault();pick(e);}};
  $("editing").oninput=()=>{drafts.set(draftKey(),$("editing").value);$("message").textContent=persist()?"草稿已本地保存，待应用":"草稿待应用，本地存储不可用";};
  $("lineTab").onclick=()=>{mode="line";persist();showEditor();};
  $("recipeTab").onclick=()=>{mode="recipe";persist();showEditor();};
  $("apply").onclick=()=>{
    try {
      const next=mode==="recipe"?JSON.parse($("editing").value):structuredClone(project);
      if(mode==="line")next.states[index].lines=$("editing").value.trim().split(/\r?\n/).map(l=>l.trim().split(/\s+/));
      F.validate(next);project=next;index=Math.min(index,next.states.length-1);loc=[0,0];
      if(mode==="recipe") drafts.clear();else {drafts.delete(draftKey());drafts.delete("recipe");}
      const stored=persist();render();$("message").textContent=(solved.conflicts.length?"发现 "+solved.conflicts.length+" 处字面冲突。":"已求解。")+(stored?"已本地保存。":"请导出配方保存。");
    } catch(e){$("message").textContent="输入未应用 · "+e.message;}
  };
  $("importBtn").onclick=()=>$("file").click();$("file").onchange=async e=>{
    const file=e.target.files[0];if(!file)return;
    try{
      if(file.size>512000)throw Error("配方上限为 500 KB");
      const p=JSON.parse(await file.text());F.validate(p);project=p;index=0;loc=[0,0];mode="line";drafts.clear();persist();render();$("message").textContent="已打开配方。";
    } catch(err){$("message").textContent="打开失败 · "+err.message;$("message").scrollIntoView({block:"center"});}
    e.target.value="";
  };
  $("exportBtn").onclick=()=>{
    const issues=solved.conflicts.length;$("exportInfo").textContent=issues?"有 "+issues+" 处冲突。可保存配方继续修订。":"导出已应用的《"+project.title+"》及其 "+project.states.length+" 个读态。";
    document.querySelectorAll("[data-out]").forEach(b=>b.disabled=!!issues && b.dataset.out!=="json");
    $("printNow").disabled=!!issues;$("exports").showModal();
  };
  $("close").onclick=()=>$("exports").close();
  $("printNow").onclick=()=>{$("exports").close();window.print();};
  document.querySelectorAll("[data-out]").forEach(b=>b.onclick=()=>{
    const kind=b.dataset.out;
    const table={trial:["text/html","试印记录.html",()=>Trial.page(project)],json:["application/json","配方.json",()=>JSON.stringify(project,null,2)],front:["image/svg+xml","正版.svg",()=>P.sheet(project,"front")],back:["image/svg+xml","背版.svg",()=>P.sheet(project,"back")],book:["text/html","逐态读本.html",()=>P.htmlDocument(project,"book")],print:["text/html","双面印样.html",()=>P.htmlDocument(project,"print")]};
    const [mime,name,create]=table[kind],url=URL.createObjectURL(new Blob([create()],{type:mime})), a=document.createElement("a");
    a.href=url;a.download=project.title+"-"+name;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1500);
  });
  render();$("message").textContent=restored||(drafts.has(draftKey())?"已恢复待应用草稿。":"");
})();
