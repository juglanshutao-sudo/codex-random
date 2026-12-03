(() => {
  const {editions,radii,ink} = Inkphase;
  const {exercise,fit} = PaperReading;
  const $ = id => document.getElementById(id);
  const words = {B:'黑',W:'白','':'未记'};
  let edition, trials;
  const cache = new Map();
  function key() { return 'inkphase.paper.1.'+edition.id; }
  function record() {
    return {length:$('length').value, values:[...document.querySelectorAll('.observed')].map(s=>s.value)};
  }
  function save() {
    const current=record();
    cache.set(key(),current);
    try {
      localStorage.setItem(key(),JSON.stringify(current));
      $('saved').textContent='本版录入已保存于当前浏览器。';
    } catch { $('saved').textContent='当前浏览器只暂存本次录入，可导出 CSV。'; }
  }
  function calibration() {
    const field=$('length');
    const value=field.valueAsNumber;
    if (field.validity.badInput || (field.value && (!Number.isFinite(value) || value<=0))) {
      $('scale').textContent='校准线长度须大于零。';
      return false;
    }
    $('scale').textContent=field.value ? '横向倍率 '+(2*value).toFixed(2)+'% · 按相同横向倍率估算盘宽 '+(120*value/50).toFixed(2)+' mm。' : '可先读墨，量好后再补长度。';
    return true;
  }
  function load() {
    edition=editions[$('edition').selectedIndex];
    history.replaceState(null,'','#'+edition.id);
    const ring=exercise(edition)[0].ring;
    $('instruction').textContent='《'+edition.name+'》用环 '+(ring+1)+'，半径 '+radii[ring]+' mm。每行从零位重新找起点，按所示方向一次拨一格。';
    trials=exercise(edition);
    let saved=cache.get(key());
    if (!saved) {
      try { saved=JSON.parse(localStorage.getItem(key())); } catch {}
    }
    const values=Array.isArray(saved?.values)?saved.values:[];
    $('length').value=typeof saved?.length==='string' ? saved.length : '';
    const groups=[-1,1].map((dir,group)=>{
      const fields=trials.slice(group*5,group*5+5).map(({phase},i)=>{
        const index=group*5+i;
        const options=['','B','W'].map(v=>'<option value="'+v+'" '+(v===values[index]?'selected':'')+'>'+words[v]+'</option>').join('');
        return '<label>第 '+phase+' 格<select class="observed" aria-label="'+(dir===1?'顺':'逆')+'时针第 '+phase+' 格">'+options+'</select></label>';
      }).join('');
      return '<fieldset><legend>'+(dir===1?'↻ 顺时针':'↺ 逆时针')+'</legend><div class="choices">'+fields+'</div></fieldset>';
    });
    $('trials').innerHTML=groups.join('');
    $('result').hidden=true; $('saved').textContent=''; calibration();
  }
  function diagnose() {
    const {values}=record();
    const fits=fit(edition,values);
    const nominal=fits[2], count=nominal.count;
    $('result').hidden=false;
    $('matches').textContent='已记 '+count+'/10 格，原位相符 '+(count-nominal.mismatches)+' 格，相异 '+nominal.mismatches+' 格。';
    const offsets=$('offsets');
    offsets.replaceChildren();
    if (!count) { $('diagnosis').textContent='填入至少一个黑白读数才能核对。';return; }
    const known=trials.map(({ring,phase,direction},i)=>{
      if(!values[i]) return '';
      const expected=ink(edition,ring,-direction*phase)?'黑':'白';
      return '<tr><td>'+(direction===1?'顺':'逆')+' '+phase+'</td><td>'+words[values[i]]+'</td><td>'+expected+'</td></tr>';
    }).join('');
    offsets.innerHTML='<details><summary>逐格看实记与原位印谱</summary><table><tr><th>转向与格</th><th>实记</th><th>印谱</th></tr>'+known+'</table></details>';
    const best=Math.min(...fits.map(x=>x.mismatches));
    const candidates=fits.filter(x=>x.mismatches===best).map(x=>x.offset>0?'+'+x.offset:String(x.offset));
    const counts=fits.map(x=>x.mismatches).join('、');
    $('diagnosis').textContent='假设盘面采样角统一偏移 −2、−1、0、+1、+2 格时，相异格数依次为 '+counts+'。最少相异 '+best+' 格的偏移候选为 '+candidates.join('、')+'。正值沿原版顺时针，每格 5°。候选只用于复查读尺对位。';
  }
  function download() {
    if (!calibration()) { $('length').focus();return; }
    const {length,values}=record();
    const rows=[['plate','ring','radius_mm','direction','phase','angle_deg','ink_observed','ink_nominal','calibration_mm']];
    trials.forEach(({ring,direction,phase},i)=>rows.push([edition.id,ring+1,radii[ring],direction===1?'CW':'CCW',phase,5*phase,values[i],ink(edition,ring,-direction*phase)?'B':'W',length]));
    const url=URL.createObjectURL(new Blob([rows.map(r=>r.join(',')).join('\r\n')+'\r\n'],{type:'text/csv;charset=utf-8'}));
    const a=document.createElement('a');a.href=url;a.download=edition.id+'-observations.csv';a.click();
    setTimeout(()=>URL.revokeObjectURL(url),1000);
  }
  $('edition').innerHTML=editions.map(e=>'<option value="'+e.id+'">'+e.no+' / '+e.name+'</option>').join('');
  if(editions.some(e=>'#'+e.id===location.hash)) $('edition').value=location.hash.slice(1);
  $('edition').onchange=load;
  $('length').oninput=()=>{calibration();save();};
  $('trials').onchange=()=>{save();if(!$('result').hidden) diagnose();};
  $('compare').onclick=diagnose; $('export').onclick=download;
  load();
})();
