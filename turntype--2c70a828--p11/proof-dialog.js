'use strict';
const ProofDesk = (() => {
  const dialog=byId('reading-dialog'), form=byId('read-form');
  let plate,record;
  function start(work,previous=null) {
    plate=M.read(work);record=previous;
    form.reset();byId('read-error').textContent='';
    byId('read-entry').hidden=Boolean(record);
    byId('read-result').hidden=!record;
    byId('read-intro').textContent='两行各 '+plate.front.length+' 格。按从左到右的顺序填写，看不清的单格输入 ?。';
    for(const side of ['front','back']){
      const svg=byId('read-'+side+'-art');
      svg.setAttribute('viewBox','0 0 '+G.width(plate.front.length)+' '+G.rows);
      svg.innerHTML=M.rects(M.view(plate,side==='back'));
      byId('read-'+side).maxLength=plate.front.length;
    }
    if(record)showResult();
    dialog.showModal();
    (record?byId('read-summary'):byId('read-front')).focus({preventScroll:true});
    dialog.scrollTop=0;
  }
  function showResult() {
    byId('read-entry').hidden=true;byId('read-result').hidden=false;
    const checks=byId('read-checks');checks.replaceChildren();let missed=0;
    for(const side of ['front','back']){
      const reverse=side==='back',items=TurnProof.inspect(record,side);
      const section=document.createElement('section');
      const headline=document.createElement('h3');
      headline.textContent=(reverse?'180°':'0°')+' · '+plate[side];section.append(headline);
      const detail=document.createElement('p');
      detail.textContent='试读 '+record.readings[side];section.append(detail);
      const list=document.createElement('div');list.className='repair-list';section.append(list);
      for(const item of items.filter(item=>!item.match)){
        missed++;
        const row=document.createElement('button');row.type='button';
        row.textContent='修整第 '+(item.slot+1)+' 格 · '+item.read+' → '+item.target;
        row.addEventListener('click',()=>{
          dialog.close();turned=reverse;selected=item.slot;cursor=[3,4];render();
          byId('board').focus();byId('board').scrollIntoView({block:'center'});
          persist('已定位至'+(reverse?'倒':'正')+'向第 '+(item.slot+1)+' 格');
        });list.append(row);
      }
      if(!list.childElementCount){const ok=document.createElement('small');ok.textContent='逐格相符';list.append(ok);}
      checks.append(section);
    }
    byId('read-summary').textContent=missed?'有 '+missed+' 个读向字格待复核':'两个方向的试读均与目标相符';
    byId('read-summary').focus();dialog.scrollTop=0;
  }
  form.onsubmit=e=>{
    e.preventDefault();
    try{record=TurnProof.make(plate,byId('read-front').value,byId('read-back').value);showResult();}
    catch(err){byId('read-error').textContent=err.message;}
  };
  byId('read-open').onclick=()=>start(project);
  byId('read-close').onclick=()=>dialog.close();
  byId('read-again').onclick=()=>{dialog.close();start(project);};
  byId('read-save').onclick=()=>{
    download(JSON.stringify(record,null,2)+'\n','application/json',plate.front+'-'+plate.back+'.turntype-proof.json');
    byId('read-saved').textContent='已下载。用「打开工程」恢复本次校样。';
  };
  dialog.addEventListener('close',()=>{byId('read-saved').textContent='';});
  return {start};
})();
