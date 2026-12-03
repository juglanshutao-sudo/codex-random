'use strict';
// Each authored phrase is a contiguous run of three notes in the movement's own stems.
const phraseStarts=[1,0,0];
const shapeNames={rise:'一路上行',crest:'先升后落',fall:'一路下行',other:'听成其他走向',unsure:'暂未辨清'};
const journalKey='absent-bass.listening.v1';
const blankPage=()=>({heard:[],choice:'',revealed:false});
let journal=[blankPage(),blankPage(),blankPage()], journalAlert='';
let clipNodes=[], clipMode=null, clipEnd=null;
function phrase(){
  const first=phraseStarts[chapter];
  return track().notes.slice(first,first+3);
}
function classify(notes){
  const [a,b,c]=notes.map(note=>note.hz);
  if(a<b && b<c)return 'rise';
  if(a>b && b>c)return 'fall';
  if(a<b && b>c)return 'crest';
  return 'other';
}
function validateJournal(data){
  if(!data || data.work!=='the-absent-bass' || data.version!==1 ||
     !Array.isArray(data.movements) || data.movements.length!==3)throw Error('format');
  return data.movements.map(entry=>{
    if(!entry || !Array.isArray(entry.heard) || entry.heard.length>3 ||
       entry.heard.some(mode=>![1,2,3].includes(mode)) || new Set(entry.heard).size!==entry.heard.length ||
       typeof entry.revealed!=='boolean' || typeof entry.choice!=='string' ||
       (entry.choice!=='' && (!Object.hasOwn(shapeNames,entry.choice) || !entry.heard.length)))throw Error('entry');
    return {heard:[...entry.heard],revealed:entry.revealed,choice:entry.choice};
  });
}
function documentJournal(){return {work:'the-absent-bass',version:1,movements:journal};}
function persistJournal(){
  try{localStorage.setItem(journalKey,JSON.stringify(documentJournal()));journalAlert='';}
  catch{journalAlert='设备存储不可写。可用「导出听记」保留这份记录。';}
}
function noteMessage(message){$('journalStatus').textContent=[message,journalAlert].filter(Boolean).join(' ');}
function readJournal(){
  try{const raw=localStorage.getItem(journalKey);if(raw!==null)journal=validateJournal(JSON.parse(raw));}
  catch{journalAlert='设备听记无法读取。可重新记录，或从 JSON 文件恢复。';}
}
function stopPhrase(){
  if(clipMode!==null)noteMessage('选句已停止。');
  if(clipEnd!==null){clearTimeout(clipEnd);clipEnd=null;}
  for(const node of clipNodes){
    node.onended=null;
    if(typeof node.stop==='function'){try{node.stop();}catch{}}
    node.disconnect();
  }
  clipNodes=[];clipMode=null;
  if(document.getElementById('stopClip'))refreshClipButtons();
}
function refreshClipButtons(){
  document.querySelectorAll('[data-clip]').forEach(button=>button.setAttribute('aria-pressed',String(clipMode===Number(button.dataset.clip))));
  $('clipReference').setAttribute('aria-pressed',String(clipMode===0));
  $('stopClip').hidden=clipMode===null;
}
async function audition(mode){
  halt();
  const job=request, m=track(), notes=phrase(), from=notes[0].start, to=notes[2].end;
  clipMode=mode;refreshClipButtons();noteMessage('正在准备选句…');
  try{
    await audioContext().resume();
    const pair=mode===0?null:await buffers(m);
    if(job!==request)return;
    const at=context.currentTime+.025;
    if(mode===0){
      for(const note of notes){
        const startAt=at+note.start-from,stopAt=at+note.end-from-.02;
        const osc=context.createOscillator(),gain=context.createGain();
        gain.gain.setValueAtTime(0,startAt);gain.gain.linearRampToValueAtTime(.17,startAt+.03);
        gain.gain.setValueAtTime(.17,stopAt-.05);gain.gain.linearRampToValueAtTime(0,stopAt);
        osc.frequency.value=note.hz;osc.connect(gain);gain.connect(context.destination);
        osc.start(startAt);osc.stop(stopAt);clipNodes.push(osc,gain);
      }
    }else{
      for(let v=0;v<2;v++)if(mode&(1<<v)){
        const src=context.createBufferSource();src.buffer=pair[v];
        src.connect(context.destination);src.start(at,from,to-from);clipNodes.push(src);
      }
    }
    const name=['三音基准','毡槌选句','簧片选句','合奏选句'][mode];
    noteMessage('正在播放'+name+'。');
    // Audio time, unlike wall-clock time, pauses if the device suspends its audio context.
    const finish=()=>{
      if(request!==job)return;
      const remaining=at+to-from-context.currentTime;
      if(remaining>0){clipEnd=setTimeout(finish,Math.max(25,remaining*1000));return;}
      stopPhrase();
      if(mode && !journal[chapter].heard.includes(mode)){
        journal[chapter].heard.push(mode);persistJournal();
      }
      showJournal();noteMessage('已听完'+name+'。');
    };
    clipEnd=setTimeout(finish,(to-from+.03)*1000);
  }catch{if(job===request){stopPhrase();noteMessage('选句音轨未能读取。可重试该选句。');}}
}
function showJournal(){
  const entry=journal[chapter], notes=phrase();
  $('phraseTime').textContent='选句 '+roman[chapter]+'　'+notes[0].start.toFixed(2)+'–'+notes[2].end.toFixed(2)+' 秒';
  $('fold').textContent=entry.revealed?'已展开':'谱页折起';
  $('scorePage').hidden=!entry.revealed;$('ref').disabled=!entry.revealed;
  $('clipReference').hidden=!entry.revealed;$('firstReading').hidden=entry.revealed;
  $('readingResult').hidden=!entry.revealed;$('shape').value=entry.choice;
  $('shape').disabled=!entry.heard.length;$('reveal').disabled=!entry.choice;
  $('skip').hidden=Boolean(entry.choice);
  $('program').textContent=entry.revealed?track().description:[
    '两次敲门声。另一人把椅子拉近，等到第二次呼吸才答。',
    '两个人隔桌递信。纸在重音之间换手，问句和回信逐渐挤在同一拍。',
    '椅脚的回声留得更久。乐声退去时，两人离开座位的时间相隔了一会儿。'][chapter];
  $('listeningPrompt').textContent=entry.revealed?'再听同一段，比较两组分音与单独的三音基准。':'不看谱，把同一句用不同声部听几遍。听完一次，就能记下低音的走向。';
  $('comparison').textContent=entry.revealed?'展开前：'+(entry.choice?shapeNames[entry.choice]:'未留判断')+'。谱中低音：'+notes.map(n=>n.name).join(' → ')+'（'+shapeNames[classify(notes)]+'）。':'';
  refreshClipButtons();noteMessage('');
}
function initJournal(){
  readJournal();
  document.querySelectorAll('[data-clip]').forEach(b=>b.onclick=()=>audition(Number(b.dataset.clip)));
  $('clipReference').onclick=()=>audition(0);
  $('stopClip').onclick=()=>{halt();noteMessage('选句已停止。');};
  $('shape').onchange=e=>{
    journal[chapter].choice=e.target.value;persistJournal();showJournal();
    noteMessage('已记下当前听感。展开谱前仍可修改。');
  };
  function reveal(skip){
    const entry=journal[chapter];if(skip)entry.choice='';
    entry.revealed=true;persistJournal();showJournal();previousPaint='';update();
  }
  $('reveal').onclick=()=>reveal(false);$('skip').onclick=()=>reveal(true);
  $('exportJournal').onclick=()=>{
    const blob=new Blob([JSON.stringify(documentJournal(),null,2)+'\n'],{type:'application/json'});
    const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download='absent-bass-listening.json';
    a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);noteMessage('三章听记已导出。');
  };
  $('importJournal').onclick=()=>$('journalFile').click();
  $('journalFile').onchange=async e=>{
    const file=e.target.files[0];e.target.value='';if(!file)return;
    try{
      if(file.size>65536)throw Error('length');
      const next=validateJournal(JSON.parse(await file.text()));
      if(journal.some(x=>x.heard.length || x.revealed) && !window.confirm('用文件中的三章听记替换此设备的听记？'))return;
      halt();journal=next;persistJournal();showJournal();previousPaint='';update();noteMessage('已读入三章听记。');
    }catch{noteMessage('文件未能读入。请选择本作品导出的听记 JSON；现有听记已保留。');}
  };
}
