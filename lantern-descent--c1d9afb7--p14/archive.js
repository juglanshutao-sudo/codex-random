'use strict';
// The archive uses the same validated action stream as the V1 save. Rendering
// a frame never replaces the active game or writes to local storage.
let archiveObserver=null;
$('sheet').addEventListener('close',()=>{
  archiveObserver?.disconnect();
  archiveObserver=null;
});

function archiveAction(system,frames,i){
  if(!i)return '在地表井口出发';
  const frame=frames[i],previous=frames[i-1],action=frame.history.at(-1);
  const here=system.nodes[previous.at].name;
  if(action==='surface')return '在地表封存矿样';
  if(action==='winch')return here+' → 地表井口（绞车）';
  if(action==='scout')return '在'+here+'探照洞口';
  return here+' → '+system.nodes[frame.at].name;
}

function archiveBag(system,frames,i){
  const frame=frames[i];
  if(!i)return '空箱出发';
  const previous=frames[i-1],action=frame.history.at(-1);
  const added=frame.bag.find(item=>!previous.bag.includes(item));
  if(frame.status==='lost'){
    const packed=frame.bag.join('、');
    return (added?'取得'+added+'。':'')+(packed?'灯灭遗失 '+packed:'灯灭时矿样箱为空');
  }
  if(action==='winch'&&previous.bag.length)return '绞车减载，遗落'+previous.bag.at(-1);
  if(added)return '取得'+added;
  if(action==='scout'){
    const labels=frame.scouted.filter(id=>!previous.scouted.includes(id)).map(id=>contents(id,system));
    return '探明 '+labels.join('、');
  }
  if(typeof action==='number'&&!previous.seen.includes(action)&&system.nodes[action].cache)return '发现油罐，补充 4 格灯油';
  return frame.status==='active'?'矿样无变化':'全部随队归档';
}

function exportLog(system,final){
  const link=document.createElement('a');
  const url=URL.createObjectURL(new Blob([E.save(system,final)+'\n'],{type:'application/json'}));
  link.href=url;
  link.download='lantern-'+system.seed.replace(/[^a-zA-Z0-9_-]/g,'_')+'-log.json';
  link.click();
  setTimeout(()=>URL.revokeObjectURL(url),1000);
}

function showLog(log){
  if(!log)return;
  const {c:system,s:final,frames}=log;
  const body=modal('EXPEDITION LOG','行动日志');
  const dialog=$('sheet');dialog.classList.add('log-sheet');
  const caption=textEl('p',system.seed+' · '+endingTitles[final.status]+' · '+final.history.length+' 次行动','log-subtitle');
  const map=textEl('div','','map log-map'),canvas=document.createElement('canvas');
  canvas.setAttribute('aria-hidden','true');
  const svg=Plate.el('svg',{id:'log-routes',role:'img','aria-label':'此行动结束时已知的洞道'});
  svg.append(Plate.el('title',{},'此行动结束时已知的洞道'));
  map.append(canvas,svg);
  const controls=textEl('div','','log-control');
  let i=frames.length-1;
  const back=button('← 上一步','',()=>render(i-1));
  const next=button('下一步 →','',()=>render(i+1));
  const count=textEl('output','','log-count');
  controls.append(back,count,next);
  const slider=document.createElement('input');
  slider.type='range';slider.min='0';slider.max=String(frames.length-1);slider.step='1';
  slider.setAttribute('aria-label','选择要复查的行动');slider.oninput=()=>render(Number(slider.value));
  const actionTitle=textEl('h3','','log-title');
  const metrics=textEl('dl','','log-metrics');
  const notes=textEl('p','','log-notes'),bag=textEl('p','','log-bag');
  const details=textEl('section','','log-detail');
  details.setAttribute('aria-live','polite');details.setAttribute('aria-atomic','true');
  details.append(actionTitle,metrics,notes,bag);
  const saveButton=button('下载日志 JSON','dlg-btn',()=>exportLog(system,final));
  const footer=textEl('div','','log-footer');
  footer.append(saveButton,textEl('span','可在“读日志”中离线复查。'));
  body.append(caption,map,controls,slider,details,footer);
  Plate.strata(canvas,system.seed);
  function drawFrameMap(){
    const frame=frames[i];
    const previousRoom=i>0&&typeof frame.history.at(-1)==='number'?frames[i-1].at:null;
    plot(system,frame,svg,false,previousRoom);
  }
  function render(index){
    i=Math.max(0,Math.min(frames.length-1,index));
    const frame=frames[i],previous=frames[Math.max(0,i-1)],delta=frame.oil-previous.oil;
    const carried=frame.status==='lost'?[]:frame.bag;
    count.value='行动 '+i+' / '+(frames.length-1);
    slider.value=String(i);slider.setAttribute('aria-valuetext',count.value);
    back.disabled=i===0;next.disabled=i===frames.length-1;
    actionTitle.textContent=archiveAction(system,frames,i);
    const driver=frame.status==='lost'?'灯灭':frame.status==='active'?'在途':'已交回';
    const costHome=E.returnRoute(system,frame).length;
    const home=frame.status==='active'?costHome+' 格':frame.status==='lost'?'未归队':'已归队';
    metrics.replaceChildren();
    const values=[
      ['灯油'+(delta?' ('+(delta>0?'+':'')+delta+')':''),frame.oil+' 格'],
      ['已知回程',home],
      ['矿样 · '+driver,carried.length+' 种']
    ];
    for(const [k,v] of values){
      const col=textEl('div','');col.append(textEl('dt',k),textEl('dd',v));metrics.append(col);
    }
    const reserve=frame.oil-costHome;
    const budget=frame.status==='active'&&frame.at!==0?' · '+(reserve>=0?'走回井口后余 '+reserve+' 格油':'步行返回还差 '+(-reserve)+' 格油'):'';
    notes.textContent=archiveBag(system,frames,i)+budget;
    bag.textContent=(frame.status==='active'?'箱内':frame.status==='lost'?'交回':'归档')+' · '+(carried.join('、')||'空');
    drawFrameMap();
  }
  render(i);
  archiveObserver?.disconnect();
  archiveObserver=new ResizeObserver(drawFrameMap);
  archiveObserver.observe(map);
  slider.focus({preventScroll:true});
}

function openLogFile(){
  const body=modal('EXPEDITION LOG','读取结案日志');
  body.append(textEl('p','选择已下载的勘探 JSON。逐步核对地图、灯油和矿样。当前游戏会保留。'));
  const input=document.createElement('input');
  input.type='file';input.accept='.json,application/json';input.setAttribute('aria-label','选取结案日志 JSON');
  const error=textEl('p','','file-error');error.setAttribute('role','alert');
  input.onchange=async()=>{
    const file=input.files[0];if(!file)return;
    let log=null;
    try{if(file.size<=16384)log=E.readLog(await file.text());}catch{}
    if(!input.isConnected||!$('sheet').open||input.files[0]!==file)return;
    if(log)showLog(log);
    else error.textContent='无法读取。请选择 16 KB 以内、已结案且行动合法的 Lantern Descent 日志。';
    input.value='';
  };
  body.append(input,error);input.focus();
}
$('read-log').onclick=openLogFile;
