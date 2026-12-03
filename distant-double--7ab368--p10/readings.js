'use strict';
function downloadJson(name,data){
  const link=document.createElement('a');
  link.href=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}));
  link.download=name;link.click();setTimeout(()=>URL.revokeObjectURL(link.href),1500);
}
$('saveRecipe').onclick=()=>{
  if(!ready){$('status').textContent='制版完成后可保存校样。';return;}
  const p=plates[selected];
  downloadJson('双频校样-'+p.name+'.json',{format:'distant-proof/1',plate:p.code,
    low:Number($('sigmaL').value),high:Number($('sigmaH').value),scale:Number($('scale').value)});
};
$('loadRecipe').onclick=()=>$('recipeFile').click();
$('recipeFile').onchange=async event=>{
  const file=event.target.files[0];if(!file)return;
  try{
    if(file.size>4096)throw Error('参数文件过大');
    const rec=JSON.parse(await file.text());
    const i=plates.findIndex(p=>p.code===rec?.plate);
    if(rec?.format!=='distant-proof/1'||i<0||!validInk(rec.low,rec.high)
       ||!Number.isInteger(rec.scale)||rec.scale<8||rec.scale>100)throw Error('无效的版号、半径或尺度');
    remember(i,rec.low,rec.high);
    await select(i);$('scale').value=rec.scale;size();$('proof').open=true;
    $('status').textContent='已打开 '+plates[i].name+' 的校样。';
  }catch(e){$('status').textContent='未打开参数文件。'+e.message;}
  finally{event.target.value='';}
};
let trials=[],answers=[],readingGeneration=0;
function makeTrials(){
  const deck=plates.flatMap((_,i)=>[36,100,240].map(width=>({i,width})));
  for(let i=deck.length-1;i>0;i--){
    const j=Math.floor(Math.random()*(i+1));
    [deck[i],deck[j]]=[deck[j],deck[i]];
  }
  return deck;
}
async function present(){
  const token=++readingGeneration;
  const trial=trials[answers.length];
  $('answerForm').hidden=!trial;$('blindWell').hidden=!trial;
  if(!trial){
    $('readingPrompt').textContent='九次记录完成。现在可以对照原版的两层题材。';
    const table=document.createElement('table');
    for(const row of answers){
      const tr=table.insertRow();
      for(const value of [row.plate+' · '+row.width+' px',row.response||'略过',row.near+' / '+row.far])
        tr.insertCell().textContent=value;
    }
    const save=document.createElement('button');save.id='exportReading';save.textContent='导出九条观察';
    save.onclick=()=>downloadJson('双频盲读记录.json',{format:'distant-observations/1',answers});
    $('observations').replaceChildren(table,save);save.focus();return;
  }
  $('answerNext').disabled=true;$('answer').value='';$('blindPlate').hidden=true;
  $('readingPrompt').textContent='第 '+(answers.length+1)+' / 9 幅 · 所有记录完成后揭示题材';
  try{
    const result=await original(trial.i);
    if(token!==readingGeneration||!$('reading').open)return;
    const w=trial.width,h=Math.round(.75*w),canvas=$('blindPlate');
    canvas.width=w;canvas.height=h;
    const sampler=PrintEngine.areaSampler(result.buffers[0],640,480);
    canvas.getContext('2d').putImageData(new ImageData(sampler(w,h),w,h),0,0);
    canvas.hidden=false;$('answerNext').disabled=false;$('answer').focus({preventScroll:true});
  }catch{if(token===readingGeneration)$('readingPrompt').textContent='盲读印样加载失败，请重新打开。';}
}
$('startReading').onclick=()=>{
  trials=makeTrials();answers=[];$('observations').replaceChildren();
  $('reading').showModal();present();
};
$('closeReading').onclick=()=>$('reading').close();
$('reading').onclose=()=>{readingGeneration++;};
$('answerForm').onsubmit=e=>{
  e.preventDefault();if($('answerNext').disabled||answers.length>=trials.length)return;
  const {i,width}=trials[answers.length],p=plates[i];
  answers.push({plate:p.name,width,near:p.nearTitle,far:p.farTitle,response:$('answer').value.trim()});
  present();
};
