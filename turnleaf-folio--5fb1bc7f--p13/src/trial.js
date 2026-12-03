(function(root,factory){
  const api=factory();
  if(typeof module==="object"&&module.exports)module.exports=api;else root.Trial=api;
})(globalThis,function(){
  "use strict";
  function run(){
    const $=id=>document.getElementById(id);
    const project=JSON.parse($("source").textContent);
    const edits=new Map(), fields=["kind","stock","frontRuler","backRuler","dx","dy","note"];
    let selected=project.states.findIndex(s=>s.folds.length===2),graded=false;
    if(selected<0)selected=0;
    const output=$("out");
    function paint(){
      $("state").value=String(selected);
      const state=project.states[selected];
      $("order").textContent=state.folds.length?"完全展开 → "+state.folds.map(w=>w==="L"?"左翼向内折":"右翼向内折").join(" → "):"保持平摊，读中央纸格";
      $("grid").replaceChildren();
      const table=document.createElement("div");table.className="grid";table.style.gridTemplateColumns="repeat("+project.cols+",1fr)";
      for(let r=0;r<project.rows;r++)for(let c=0;c<project.cols;c++){
        const key=[selected,r,c].join("."),lbl=document.createElement("label"),input=document.createElement("input");
        lbl.textContent=(r+1)+" 行 "+(c+1)+" 列";input.value=edits.get(key)||"";input.maxLength=16;input.dataset.pos=key;
        input.oninput=()=>{edits.set(key,input.value.trim());graded=false;$("counts").textContent="";output.replaceChildren();};
        lbl.append(input);table.append(lbl);
      }
      $("grid").append(table);
      if(graded)grade(false);else output.replaceChildren();
    }
    function measurements(){
      const vals=Object.fromEntries(fields.map(k=>[k,$(k).value]));
      return vals;
    }
    function results(){
      return project.states.flatMap((s,i)=>s.lines.flatMap((line,r)=>line.map((expected,c)=>{
        const actual=edits.get([i,r,c].join("."))||"";
        return {state:i,name:s.name,row:r+1,col:c+1,expected,actual,result:!actual?"未读":actual==="□"?"遮挡":actual===expected?"相符":"错读"};
      })));
    }
    function grade(reveal){
      graded=true;const rs=results(),summary={};for(const row of rs)summary[row.result]=(summary[row.result]||0)+1;
      $("counts").textContent=["相符","错读","遮挡","未读"].map(k=>k+" "+(summary[k]||0)).join("　");
      output.replaceChildren();
      for(const row of rs.filter(x=>x.state===selected)){
        const line=document.createElement("div");line.textContent=row.row+"."+row.col+"　"+row.result+(row.actual?"　记录「"+row.actual+"」":"")+(row.actual?" / 原句「"+row.expected+"」":"");
        if(["错读","遮挡"].includes(row.result))line.className="issue";output.append(line);
      }
      if(reveal)$("status").textContent="已核对已录入的格。";
    }
    function save(){
      if(!$("kind").value){$("status").textContent="请先选择记录来源。";$("kind").focus();return;}
      if($("kind").value==="paper" && (!$("stock").value.trim()||!$("frontRuler").value||!$("backRuler").value||!$("dx").value||!$("dy").value)){
        $("status").textContent="纸上试印需要纸张、两面标尺及正视偏移读数。零偏移请填 0。";return;
      }
      if(fields.some(k=>!$(k).checkValidity())){$("status").textContent="请检查毫米读数的允许范围。";return;}
      const pack={format:"turnleaf-trial/1",project,recorded:new Date().toISOString(),measurements:measurements(),selected,observations:Object.fromEntries(edits),results:results()};
      const a=document.createElement("a"),url=URL.createObjectURL(new Blob([JSON.stringify(pack,null,2)],{type:"application/json"}));
      a.href=url;a.download=project.title+"-试印记录.json";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);$("status").textContent="记录已导出，含每个实读字格与观察来源。";
    }
    project.states.forEach((s,i)=>{const opt=document.createElement("option");opt.value=i;opt.textContent=(i+1)+" · "+s.name;$("state").append(opt);});
    $("title").textContent=project.title+" · 试印记录";document.title=$("title").textContent;
    $("state").onchange=()=>{selected=Number($("state").value);graded=false;$("counts").textContent="";paint();};
    $("grade").onclick=()=>grade(true);$("save").onclick=save;
    $("load").onchange=async e=>{
      try{
        const file=e.target.files[0];if(!file)return;
        if(file.size>1500000)throw Error("文件过大");
        const v=JSON.parse(await file.text());
        if(v.format!=="turnleaf-trial/1"||JSON.stringify(v.project)!==JSON.stringify(project))throw Error("记录不属于此份配方");
        if(!v.measurements||!v.observations||Array.isArray(v.observations)||!["paper","digital"].includes(v.measurements.kind)||!Number.isInteger(v.selected)||!project.states[v.selected])throw Error("记录格式不完整");
        const entries=Object.entries(v.observations);
        for(const [key,word] of entries){const [i,r,c]=key.split(".").map(Number);if(!/^\d+\.\d+\.\d+$/.test(key)||typeof word!=="string"||word.length>16||!project.states[i]?.lines[r]?.[c])throw Error("记录字格无效");}
        for(const k of fields)if(typeof v.measurements[k]!=="string")throw Error("纸张记录不完整");
        edits.clear();for(const [k,w] of entries)edits.set(k,w);
        fields.forEach(k=>$(k).value=v.measurements[k]);selected=v.selected;graded=false;$("counts").textContent="";paint();$("status").textContent="已重开记录。";
      }catch(err){$("status").textContent="打开失败 · "+err.message;}e.target.value="";
    };
    paint();
  }
  function page(p){
    const data=JSON.stringify(p).replace(/</g,"\\u003c");
    return `<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>试印记录</title><style>*{box-sizing:border-box}body{max-width:760px;margin:auto;padding:24px;background:#f6f3e7;color:#243e32;font:15px/1.6 Arial,"Noto Sans CJK SC",sans-serif}h1,h2{font-family:Georgia,"Noto Serif CJK SC",serif}h1{margin:8px 0 2px;font-size:32px}h2{font-size:21px;margin:20px 0 4px}p{margin:6px 0 14px}section{border-top:1px solid #a2af98;padding-bottom:12px}label{display:block;font-size:13px}input,select,button{font:inherit;color:inherit;padding:6px;border:1px solid #899781;background:#fffdf4;max-width:100%}input,select{width:100%;display:block}button{cursor:pointer;margin:5px 4px 4px 0}.main{background:#264239;color:white}.grid,.measure{display:grid;gap:8px}.measure{grid-template-columns:repeat(2,minmax(0,1fr))}.grid input{font-size:21px}.issue{color:#973820}#counts{font-weight:bold;margin:7px 0}#out>div{border-top:1px dotted #bdc3ae}#order{font-weight:bold}#status{color:#85402a}small{letter-spacing:.13em;color:#657361}@media(max-width:500px){body{padding:15px}.grid{gap:5px}h1{font-size:25px}}</style><main><small>TURNLEAF FOLIO / PRESS PROOF</small><h1 id="title"></h1><p>先按折序逐格抄录可见文字，再核对原稿。标作「□」表示遮挡，空格表示尚未观察。</p>
<section><h2>样张与套准</h2><div class="measure"><label>记录来源<select id="kind"><option value="">请选择</option><option value="paper">纸上实测</option><option value="digital">数字演练</option></select></label><label>纸张 / 克重<input id="stock" maxlength="100"></label><label>正版 50 mm 标尺实长<input id="frontRuler" type="number" step=".01" min="25" max="75"></label><label>背版 50 mm 标尺实长<input id="backRuler" type="number" step=".01" min="25" max="75"></label><label>对光水平偏移 mm（向右为正）<input id="dx" type="number" step=".01" min="-50" max="50"></label><label>对光垂直偏移 mm（向下为正）<input id="dy" type="number" step=".01" min="-50" max="50"></label></div><p>两面分别量尺。从正版朝光看，测左上单点十字中背标相对正标的位移。其余角若有不同，请在备注记录各角，数字平移模型只适合近似一致的偏移。</p><label>打印机、缩放设置及其余角偏差<input id="note" maxlength="280"></label></section>
<section><h2>折后盲读</h2><label>读态<select id="state"></select></label><p id="order"></p><div id="grid"></div><button id="grade" class="main">核对已录字格</button><div id="counts"></div><div id="out"></div></section>
<section><h2>保存记录</h2><button id="save" class="main">导出记录 JSON</button><label>重开本作品的记录<input type="file" id="load" accept=".json"></label><p id="status" role="status"></p></section></main><script type="application/json" id="source">`+data+`</script><script>(`+run.toString()+`)();</script></html>`;
  }
  return {page};
});
