"use strict";
(() => {
  const $=id=>document.getElementById(id);
  const {edgeNames,sample,validate,solve,placementAt}=QuiltEngine;
  const {esc,thumb,map}=QuiltArt;
  const icons={
    target:'<circle cx="10" cy="10" r="6"/><circle cx="10" cy="10" r="2"/><path d="M10 1v3m0 12v3M1 10h3m12 0h3"/>',
    open:'<path d="M2 15V5h6l2 2h6v3m-14 6 3-7h13l-3 7z"/>',
    save:'<path d="M3 3h11l3 3v11H3zM6 3v5h7V3M6 17v-6h8v6"/>',
    download:'<path d="M10 2v10m-4-4 4 4 4-4M3 13v4h14v-4"/>',
    settings:'<path d="M2 6h7m4 0h5M2 14h3m4 0h9"/><circle cx="11" cy="6" r="2"/><circle cx="7" cy="14" r="2"/>',
    pin:'<path d="M6 3h8l-1.5 5 2.5 3H5l2.5-3zM10 11v6"/>',
    lift:'<path d="m3 14 8-10 6 5-7 9H7zM10 18h8m-12-7 6 5"/>',
    grid:'<path d="M3 3h14v14H3zm0 7h14M10 3v14"/>',
    zoom:'<circle cx="8.5" cy="8.5" r="5.5"/><path d="m13 13 4 4M6 8.5h5M8.5 6v5"/>',
    shuffle:'<path d="M2 5h3c4 0 6 10 10 10h3m-3-3 3 3-3 3M2 15h3c2 0 3-2 4-4m2-3c1-2 2-3 4-3h3m-3-3 3 3-3 3"/>',
    regenerate:'<path d="M16 7a7 7 0 1 0 1 6M16 2v5h-5"/>',
    plus:'<path d="M3 10h14M10 3v14"/>',edit:'<path d="m3 16 1-5 9-9 4 4-9 9zm8-12 4 4"/>',close:'<path d="m4 4 12 12m0-12L4 16"/>'
  };
  document.querySelectorAll("[data-icon]").forEach(el=>el.insertAdjacentHTML("afterbegin",'<svg aria-hidden="true" class="icon" viewBox="0 0 20 20">'+icons[el.dataset.icon]+'</svg>'));
  const dirs=["North","East","South","West"];
  let project=sample(),selected=project.tiles[3].id,mode="place",grid=false,zoom=1,focusCell=0;
  let result={status:"working",map:null,witness:null},worker=null,workerURL=null,run=0,noticeTimer,draft;
  const address=i=>String.fromCharCode(65+i%project.width)+String(Math.floor(i/project.width)+1).padStart(2,"0");
  const chosen=()=>project.tiles.find(t=>t.id===selected);
  function say(message){
    $("notice").textContent=message;clearTimeout(noticeTimer);
    noticeTimer=setTimeout(()=>$("notice").textContent="",6000);
  }
  function paintSelection(){
    const t=chosen();
    for(const btn of $("tiles").children)btn.setAttribute("aria-pressed",String(btn.dataset.id===selected));
    $("selname").textContent=t.name;$("brush-name").textContent=t.name;
    $("edges").innerHTML=t.edges.map((code,i)=>'<div class="edge-tag"><b>'+dirs[i][0]+'</b><i class="dot code'+code+'"></i>'+edgeNames[code]+'</div>').join("");
    $("hint").textContent=mode==="place"?"Choose a specimen, then click a map cell to pin it. The other cells refit around your pin.":"Click a pinned cell to release it. Arrow keys move between cells. Enter applies the current tool.";
  }
  function paintLibrary(){
    $("tiles").innerHTML=project.tiles.map((t,i)=>'<button class="specimen" data-id="'+esc(t.id)+'" title="'+esc(t.name)+'" aria-label="Select '+esc(t.name)+'">'+thumb(t,"spec"+i)+'<span class="label">'+esc(t.name)+'</span></button>').join("");
    $("tilecount").textContent=project.tiles.length+" tiles";$("add").disabled=project.tiles.length>=24;
    paintSelection();
  }
  function feedback(){
    const count=Object.keys(project.pins).length,el=$("feedback");
    const pins=count+" "+(count===1?"pin":"pins");el.classList.toggle("error",["conflict","limit"].includes(result.status));
    if(result.status==="working"){el.textContent="Solving edge constraints…";return;}
    if(result.status==="limit"){el.textContent="Search limit reached. Change the seed or lift a pin to retry.";return;}
    if(result.status==="conflict"){
      const w=result.witness,a=w.fromEdges.map(c=>edgeNames[c]).join("/"),b=w.toEdges.map(c=>edgeNames[c]).join("/");
      el.textContent='No compatible map. Last blocked seam: '+address(w.from)+' '+dirs[w.direction].toLowerCase()+' ('+a+') meets '+address(w.to)+' ('+b+'). Edit an edge or lift a pin.';return;
    }
    el.innerHTML='<strong>Edges matched</strong><span>· '+pins+' · '+result.stats.backtracks+' backtracks</span>';
  }
  function paintMap(){
    const keyboardOnMap=$("cells").contains(document.activeElement);
    $("drawing").innerHTML=map(project,result);
    const w=project.width,h=project.height,repeat=n=>"repeat("+n+",1fr)";
    $("size").textContent=w+" × "+h+" cells";$("rulerX").style.gridTemplateColumns=repeat(w);$("rulerY").style.gridTemplateRows=repeat(h);
    $("rulerX").innerHTML=Array.from({length:w},(_,i)=>"<span>"+String.fromCharCode(65+i)+"</span>").join("");
    $("rulerY").innerHTML=Array.from({length:h},(_,i)=>"<span>"+String(i+1).padStart(2,"0")+"</span>").join("");
    $("cells").style.gridTemplateColumns=repeat(w);$("cells").style.gridTemplateRows=repeat(h);
    const bad=result.witness?[result.witness.from,result.witness.to]:[];
    $("cells").innerHTML=Array.from({length:w*h},(_,i)=>{
      const id=project.pins[i]||(result.map && result.map[i]),t=project.tiles.find(x=>x.id===id),pinned=Boolean(project.pins[i]);
      const title=address(i)+" · "+(t?t.name:"unresolved")+(pinned?" · pinned":"");
      return '<button data-cell="'+i+'" tabindex="'+(i===focusCell?0:-1)+'" class="'+(pinned?"pinned ":"")+(bad.includes(i)?"problem":"")+'" aria-label="'+esc(title)+'" title="'+esc(title)+'"></button>';
    }).join("");
    if(keyboardOnMap)$("cells").children[focusCell]?.focus({preventScroll:true});
    $("export").disabled=result.status!=="solved";feedback();
  }
  function solveNow(){
    run++;const ownRun=run;
    if(worker){worker.terminate();worker=null;}
    result={status:"working",map:null,witness:null};
    $("export").disabled=true;feedback();
    function finish(r){if(ownRun!==run)return;result=r;paintMap();if(worker){worker.terminate();worker=null;}}
    try{
      if(!workerURL)workerURL=URL.createObjectURL(new Blob(["self.onmessage=e=>self.postMessage(("+solve.toString()+")(e.data));"],{type:"application/javascript"}));
      worker=new Worker(workerURL);
      worker.onmessage=e=>finish(e.data);
      worker.onerror=()=>{if(ownRun===run)finish(solve(project));};
      worker.postMessage(project);
    }catch{finish(solve(project));}
  }
  function load(p){
    project=validate(p);if(!project.tiles.some(t=>t.id===selected))selected=project.tiles[0].id;
    $("title").textContent=project.title;$("seed").value=project.seed;focusCell=0;
    $("cells").innerHTML="";$("drawing").innerHTML="";paintLibrary();solveNow();
  }
  function changeMode(m){
    mode=m;$("place").setAttribute("aria-pressed",String(m==="place"));$("lift").setAttribute("aria-pressed",String(m==="lift"));paintSelection();
  }
  $("tiles").onclick=e=>{
    const btn=e.target.closest("button");if(!btn)return;selected=btn.dataset.id;changeMode("place");
  };
  $("place").onclick=()=>changeMode("place");$("lift").onclick=()=>changeMode("lift");
  $("grid").onclick=()=>{grid=!grid;$("grid").setAttribute("aria-pressed",String(grid));$("cells").classList.toggle("show-grid",grid);};
  $("zoom").onclick=()=>{zoom=zoom===1?1.5:zoom===1.5?2:1;$("mount").style.width=(zoom*100)+"%";$("zoom").lastChild.nodeValue=zoom+"×";};
  function setPin(cell,tileId){
    focusCell=cell;
    if(tileId)project.pins[cell]=tileId;
    else delete project.pins[cell];
    solveNow();
  }
  $("cells").onclick=e=>{
    const btn=e.target.closest("button");if(!btn)return;
    const cell=Number(btn.dataset.cell);
    if(mode==="lift" && !project.pins[cell]){say(address(cell)+" has no pin.");return;}
    setPin(cell,mode==="lift"?null:selected);
  };
  const targetCell=()=>Number($("address-row").value)*project.width+Number($("address-col").value);
  function paintAddressTile(){
    const tile=project.tiles.find(t=>t.id===$("address-tile").value);
    $("address-preview").innerHTML=tile?thumb(tile,"address-art"):"";
  }
  function paintAddress(preferred){
    const cell=targetCell(),{seams,choices}=placementAt(project,cell);
    const current=project.tiles.find(t=>t.id===project.pins[cell]);
    $("address-mark").textContent=address(cell);
    $("address-state").textContent=current?"Pinned · "+current.name:"Unpinned cell";
    $("address-lift").disabled=!current;
    const picker=$("address-tile");
    picker.replaceChildren();
    for(const t of project.tiles)if(choices.includes(t.id))picker.add(new Option(t.name,t.id));
    if(!choices.length)picker.add(new Option("No matching tile",""));
    picker.disabled=!choices.length;
    if(choices.includes(preferred))picker.value=preferred;
    $("address-pin").disabled=!choices.length;
    $("choice-count").textContent=choices.length+" of "+project.tiles.length+" tiles match adjacent pins";
    $("pin-requirements").textContent=seams.length?seams.map(s=>
      dirs[s.direction]+" needs "+edgeNames[s.edge]+" ("+address(s.neighbor)+")").join(" · "):"No adjacent pins restrict this cell.";
    paintAddressTile();
  }
  $("locate").onclick=()=>{
    clearTimeout(noticeTimer);$("notice").textContent="";
    const col=$("address-col"),row=$("address-row");
    col.replaceChildren();row.replaceChildren();
    for(let x=0;x<project.width;x++)col.add(new Option(String.fromCharCode(65+x),x));
    for(let y=0;y<project.height;y++)row.add(new Option(String(y+1).padStart(2,"0"),y));
    col.value=focusCell%project.width;row.value=Math.floor(focusCell/project.width);
    paintAddress(selected);$("addressDialog").showModal();col.focus();
  };
  [$("address-col"),$("address-row")].forEach(input=>{
    input.onchange=()=>paintAddress($("address-tile").value||selected);
  });
  $("address-tile").onchange=paintAddressTile;
  $("address-form").onsubmit=e=>{
    e.preventDefault();
    const cell=targetCell(),id=$("address-tile").value;
    if(!placementAt(project,cell).choices.includes(id))return;
    selected=id;changeMode("place");$("addressDialog").close();setPin(cell,id);
    say("Pinned "+chosen().name+" at "+address(cell)+".");
  };
  $("address-lift").onclick=()=>{
    const cell=targetCell();$("addressDialog").close();setPin(cell,null);say("Lifted pin at "+address(cell)+".");
  };
  $("cells").onkeydown=e=>{
    const i=Number(e.target.dataset.cell),w=project.width,h=project.height;
    const moves={ArrowLeft:i%w?i-1:i,ArrowRight:(i+1)%w?i+1:i,ArrowUp:i>=w?i-w:i,ArrowDown:i+w<w*h?i+w:i,Home:0,End:w*h-1};
    if(!(e.key in moves))return;e.preventDefault();focusCell=moves[e.key];e.target.tabIndex=-1;
    const btn=$("cells").children[focusCell];btn.tabIndex=0;btn.focus();
  };
  function commitSeed(){const s=$("seed");if(!s.reportValidity())return false;project.seed=s.value;return true;}
  $("generate").onclick=()=>{if(commitSeed())solveNow();};
  $("seed").onkeydown=e=>{if(e.key==="Enter")$("generate").click();};
  $("seed").onchange=()=>{if($("seed").value && project.seed!==$("seed").value){commitSeed();solveNow();}};
  $("shuffle").onclick=()=>{const nums=new Uint32Array(1);crypto.getRandomValues(nums);project.seed="fen-"+nums[0].toString(36);$("seed").value=project.seed;solveNow();};
  function download(data,type,ext){
    const url=URL.createObjectURL(new Blob([data],{type})),a=document.createElement("a");
    a.href=url;a.download=(project.title.replace(/[\\/:*?"<>|]/g,"-").trim()||"map")+"."+ext;a.click();setTimeout(()=>URL.revokeObjectURL(url),1500);
  }
  $("save").onclick=()=>{if(!commitSeed())return;download(JSON.stringify(project,null,2)+"\n","application/json","quilt.json");say("Project saved with tile rules, seed and pins.");};
  $("export").onclick=()=>{if(result.status==="solved")download('<?xml version="1.0" encoding="UTF-8"?>\n'+map(project,result,"print"),"image/svg+xml","svg");};
  $("open").onclick=()=>$("file").click();
  $("file").onchange=async()=>{
    const f=$("file").files[0];if(!f)return;
    try{if(f.size>256000)throw Error("Project exceeds 256 kB.");const p=validate(JSON.parse(await f.text()));load(p);say("Opened "+p.title+".");}
    catch(err){say("Could not open project. "+err.message);}
    $("file").value="";
  };
  const edgeSelects=dirs.map((name,i)=>'<label>'+name+'<select id="edge'+i+'">'+edgeNames.map((v,j)=>'<option value="'+j+'">'+v+'</option>').join("")+'</select></label>');
  $("edits").innerHTML=edgeSelects.join("");
  function readDraft(){return {...draft,name:$("tile-name").value.trim(),motif:$("motif").value,edges:dirs.map((_,i)=>Number($("edge"+i).value))};}
  function preview(){$("tile-preview").innerHTML=thumb(readDraft(),"preview");}
  function editTile(add){
    draft=structuredClone(chosen());
    if(add){let i=1;while(project.tiles.some(t=>t.id==="t"+i))i++;draft.id="t"+i;draft.name="New specimen";}
    $("tileheading").textContent=add?"New tile":"Edit tile";$("tile-name").value=draft.name;$("motif").value=draft.motif;
    draft.edges.forEach((v,i)=>$("edge"+i).value=v);$("delete-tile").hidden=add;$("delete-tile").disabled=project.tiles.length<=1;
    preview();$("tileDialog").showModal();$("tile-name").focus();$("tile-name").select();
  }
  $("add").onclick=()=>editTile(true);$("edit").onclick=()=>editTile(false);
  $("tileform").oninput=preview;
  $("tileform").onsubmit=e=>{
    e.preventDefault();const tile=readDraft();
    if(!tile.name){say("Enter a tile name.");return;}
    const i=project.tiles.findIndex(t=>t.id===tile.id);
    if(i<0)project.tiles.push(tile);else project.tiles[i]=tile;
    selected=tile.id;$("tileDialog").close();paintLibrary();solveNow();
  };
  $("delete-tile").onclick=()=>{
    if(project.tiles.length<=1)return;
    if(!confirm("Delete "+draft.name+" and any pins using it?"))return;
    project.tiles=project.tiles.filter(t=>t.id!==draft.id);
    for(const [i,id] of Object.entries(project.pins))if(id===draft.id)delete project.pins[i];
    selected=project.tiles[0].id;$("tileDialog").close();paintLibrary();solveNow();
  };
  $("settings").onclick=()=>{$("map-name").value=project.title;$("width").value=project.width;$("height").value=project.height;$("settingsDialog").showModal();};
  $("settingsform").onsubmit=e=>{
    e.preventDefault();const title=$("map-name").value.trim();if(!title){say("Enter a map title.");return;}
    const w=Number($("width").value),h=Number($("height").value),pins={};
    for(const [i,id] of Object.entries(project.pins)){
      const x=Number(i)%project.width,y=Math.floor(Number(i)/project.width);if(x<w&&y<h)pins[y*w+x]=id;
    }
    $("settingsDialog").close();load({...project,title,width:w,height:h,pins});
  };
  for(const btn of document.querySelectorAll(".dismiss"))btn.onclick=()=>btn.closest("dialog").close();
  load(project);
})();
