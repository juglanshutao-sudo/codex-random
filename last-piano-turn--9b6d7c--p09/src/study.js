"use strict";
// The study works on the recorded act plus a hypothetical transition.
// Its buttons have no reference to the playing controls or save operation.
function createStudy(readRecord,levels,names) {
  const get=id=>document.getElementById(id);
  let act=0,cursor=0,selected="",follow=true,lastRecord,lastLength=-1;
  function latest(){
    follow=true; selected=""; lastRecord=null;
    sync();
  }
  function sync(){
    if(!get("study").open)return;
    const record=readRecord(),last=record.acts.length-1;
    const length=record.acts[last].length;
    if(follow && (lastRecord!==record || lastLength!==length || act!==last)){
      act=last;cursor=length;selected="";
    }
    lastRecord=record;lastLength=length;
    act=Math.min(act,last);
    cursor=Math.min(cursor,record.acts[act].length);
    show(record);
  }
  function show(record){
    const chapter=levels[act], log=record.acts[act];
    const state=PianoRules.replay(chapter,log.slice(0,cursor));
    const {current,choices}=PianoRules.compare(chapter,state);
    get("studyAct").replaceChildren(...record.acts.map((_,i)=>new Option("第"+"一二三四五"[i]+"幕 · "+levels[i].title,String(i))));
    get("studyAct").value=String(act);
    get("studyCursor").max=String(log.length);get("studyCursor").value=String(cursor);
    get("studyCursor").disabled=log.length===0;
    get("studyStep").value="第 "+cursor+" / "+log.length+" 步";
    get("studyPrev").disabled=cursor===0;get("studyNext").disabled=cursor===log.length;
    get("studyCost").textContent="当前棋位 · "+(current===null?"无法到达落位":current===0?"两端已落位":"距落位最少 "+current+" 步");
    get("studyActual").textContent=cursor<log.length?"记录里的下一步："+names[log[cursor]]+"。":"已到本幕记录末尾。";
    const picked=choices.find(option=>option.action===selected);
    let shown=state, mark=null,pivot="T";
    let note=current===0?"本幕已落位。拖动步数可回看搬入前的路线。":"点选一种走法查看结果，原局步数会保留。";
    if(picked){
      pivot=picked.action.startsWith("K")?"K":"T";
      if(picked.blocked.length){
        mark=picked;
        const outside=picked.blocked.some(([x,y])=>x<0||y<0||x>=chapter.rows[0].length||y>=chapter.rows.length);
        note=names[picked.action]+"无法执行。"+(outside?"越过舞台边缘。":"道具挡在 "+picked.blocked.map(position).join("、")+"。");
      }else{
        if(current!==null && picked.remaining!==null)
          get("studyCost").textContent="原位最少 "+current+" 步 · 试放后还需 "+picked.remaining+" 步";
        shown=picked.next;
        mark=picked.sweep.length?picked:null;
        note=names[picked.action]+"之后，琴尾 "+position(shown[0])+"、琴键 "+position(shown[1])+"。"+
          (picked.remaining===null?"从这里无法落位。":"再走至少 "+picked.remaining+" 步可落位。");
      }
    }
    paintBoard(get("studyBoard"),chapter,shown,pivot,mark);
    get("studyNote").textContent=note;
    const container=get("choices");
    // Stable buttons retain keyboard focus when a choice redraws the preview.
    if(choices.length && !container.childElementCount){
      for(const option of choices){
        const b=document.createElement("button");b.dataset.action=option.action;
        b.addEventListener("click",()=>{selected=option.action;sync();});
        container.append(b);
      }
    }
    if(!choices.length)container.replaceChildren();
    for(const option of choices){
      const b=container.querySelector('[data-action="'+option.action+'"]');
      b.setAttribute("aria-pressed",String(option.action===selected));
      const label=option.blocked.length?"受阻":option.extra===null?"无法落位":option.extra===0?"最短路线":"多走 "+option.extra+" 步";
      b.innerHTML='<span>'+names[option.action]+'</span><small>'+label+'</small>';
    }
  }
  function at(step){
    const acts=readRecord().acts;
    cursor=step;follow=act===acts.length-1 && cursor===acts[act].length;
    selected="";sync();
  }
  get("study").addEventListener("toggle",sync);
  get("studyAct").onchange=e=>{act=Number(e.target.value);at(readRecord().acts[act].length);};
  get("studyCursor").oninput=e=>at(Number(e.target.value));
  get("studyPrev").onclick=()=>at(cursor-1);
  get("studyNext").onclick=()=>at(cursor+1);
  get("studyLive").onclick=latest;
  return {sync,latest};
}
