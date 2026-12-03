'use strict';
const el=id=>document.getElementById(id), KEY='baishao.paper-recourse.v1';
let s=newCase(),storageOk=true,readError=false,confirmAction=null,noticeTimer;
let diskSnapshot=null;
function restore(raw){
 if(raw===null)return newCase();
 try{
   const stored=JSON.parse(raw);
   if(validSave(stored))return stored;
 }catch{}
 readError=true;
 return newCase();
}
try{
 diskSnapshot=localStorage.getItem(KEY);
 s=restore(diskSnapshot);
}catch{storageOk=false;}
function receive(raw){
 diskSnapshot=raw;
 s=restore(raw);
 confirmAction=null;
 if(el('modal').open)el('modal').close('cancel');
 draw();
 notice(readError?'旧进度无法读取，已从卷首开始':'已同步另一标签页的进度');
 readError=false;
}
window.addEventListener('storage',event=>{
 if(event.key!==KEY&&event.key!==null)return;
 try{
   const raw=localStorage.getItem(KEY);
   if(raw!==diskSnapshot)receive(raw);
 }catch{storageOk=false;draw();}
});
function notice(t){clearTimeout(noticeTimer);el('notice').textContent=t;noticeTimer=setTimeout(()=>el('notice').textContent='',3200);}
function ask(title,paragraphs,action,label){
 confirmAction=action;el('dialogTitle').textContent=title;el('dialogCopy').replaceChildren(...paragraphs.map(t=>node('p',t)));el('accept').hidden=!action;el('accept').textContent=label||'';el('modal').showModal();
}
function node(tag,text){const n=document.createElement(tag);n.textContent=text;return n;}
async function commit(next,msg,jump=true){
 const expected=diskSnapshot;
 function write(){
   try{
     const current=localStorage.getItem(KEY);
     if(current!==expected){
       receive(current);
       return;
     }
     const serialized=JSON.stringify(next);
     localStorage.setItem(KEY,serialized);
     diskSnapshot=serialized;
     storageOk=true;
   }catch{storageOk=false;}
   s=next;
   draw();
   if(jump){
     el('chapter').focus({preventScroll:true});
     document.querySelector('article').scrollIntoView({block:'start'});
   }
   if(msg)notice(msg);
 }
 // The comparison and write share one origin-wide lock on secure origins.
 if(navigator.locks)await navigator.locks.request(KEY,write);
 else write();
}
const filingNotes={
 note:'附注随原页装订。下一个查卷人还能同时看到旧字和你的说明。',
 token:'目录添了一件物证。袋子里的扣子替何老师保管着她不愿写下的名字。',
 correct:'补录表只改人次。三份证词各自回答了一件事：报表怎样改过，扩音器给谁用，孩子们有没有到岸。',
 silence:'来信暂编待考。抽屉还没有锁，你给下次值班的自己留了位置。',
 signed:'老渡工自己签了名。由他承担改字的责任，孩子们的名字仍然留在那条船上。'
};
function showCasefile(scene){
 const file=el('casefile');
 file.open=false;
 file.hidden=!scene.end;
 if(!scene.end)return;
 const id=s.trail.at(-1);
 el('filingSummary').textContent=filingNotes[id];
 el('paperTrail').textContent=s.trail.map(page=>scenes[page].time.split(' · ').at(-1)).join('　→　');
 const sourceList=el('sourceList');
 sourceList.replaceChildren();
 if(!s.learned.length){
   sourceList.append(node('p','本卷没有取得证词。信和船票还在。'));
   return;
 }
 for(const fact of s.learned){
   const [page,source]=Object.entries(scenes).find(([,entry])=>entry.fact===fact);
   const onPaper=s.trail.includes(page);
   const evidence=node('button',facts[fact][0]);
   evidence.className='source';
   evidence.dataset.source=fact;
   evidence.append(node('small',onPaper?'卷上段落':'从撤回处带回'),node('span','重读 ↗'));
   evidence.onclick=()=>ask(source.title,[source.time,...source.body]);
   sourceList.append(evidence);
 }
}
function testimonyResponse(id){
 const heard=f=>s.learned.includes(f);
 if(id==='teacher'&&heard('ink')&&heard('horn')){
   return '你把报表里那个六，和老冉的赊账条，一样一样念给她听。何老师用指尖在桌面虚写了个六。她这一次没有拿橡皮擦。';
 }
 if(id==='ledger'&&heard('horn')){
   return '你说，赊账条上的小鱼缺了一角。老人叠报纸的手停了下来：“那枚章……你跟我来，灶间暖和些。”';
 }
 if(id==='shop'&&heard('ink')){
   return '你在柜台的雾气上画出那个被墨水盖住的六。老冉从抽屉里取出一把钥匙：“后院是老渡工家。他有话一直没找到人说。”';
 }
 return '';
}
function draw(){
 const id=s.trail.at(-1),c=scenes[id],m=scenes[s.trail[s.mark]],k=s.learned;
 el('sceneNo').textContent=c.end?c.no:'段落 '+c.no;el('sceneTime').textContent=c.time;el('chapter').textContent=c.title;
 let prose=c.body;
 if(id==='desk'&&k.length)prose=['砚台还压着来信。外头那杆卖鱼的秤，又在你眼前慢慢低下去。你刚走过的那段路，纸上已经没有了。',k.includes('ink')?'你仍记得零字里那条翘起的尾巴。把纸朝窗边一举，那条尾巴果然又出现了。':'你的指尖还记得那件物证，眼前的档案却和拆封时一样薄。',k.includes('horn')?'缺角的小鱼章还在你心里。带着它的来历，值班房里那个人也许肯把话再说下去。':'这一次，你可以换一扇门去敲。'];
 el('copy').replaceChildren(...prose.map(t=>{const p=node('p',t);if(t.startsWith('“')&&t.endsWith('”'))p.className='quote';return p;}));
 const response=testimonyResponse(id);
 if(response)el('copy').append(node('p',response));
 showCasefile(c);
 el('choices').replaceChildren(...options(s).map(([to,label])=>{const b=node('button',label);b.className='choice';b.dataset.to=to;if(scenes[to].end){const indicator=node('small','结卷');b.append(indicator);}b.append(node('span','→'));b.onclick=()=>commit(advance(s,to),scenes[to].fact&&!s.learned.includes(scenes[to].fact)?'证词已记入卷边手记':null);return b;}));
 if(c.end){const b=node('button',canRewind(s)?'撤回至书签，另作选择':'另开一卷');b.className='choice';b.dataset.end='';b.append(node('span','↗'));b.onclick=()=>el(canRewind(s)?'undo':'restart').click();el('choices').append(b);}
 el('mobileMark').textContent='书签在段落 '+m.no+' · '+(s.left?'可撤回 '+s.left+' 次':'撤回联已用尽');
 el('mobileCost').textContent=s.left?'撕一联，即可回到书签。纸上经历撤去，已读证词保留。':'已用完两联。本卷还能继续阅读，已读证词可在卷边手记中查阅。';
 el('costHint').textContent=s.left?'每次撤回撕去一联，已读证词随你回到书签。':'两联已用尽，无法再撤回。本卷证词仍可查阅。';
 el('pageMark').textContent='段落 '+m.no;el('currentMark').textContent=m.title;const pinned=s.mark===s.trail.length-1;el('pin').disabled=pinned||!!c.end;el('pin').textContent=pinned?'书签在此页':'夹在此页';el('undo').disabled=!canRewind(s);el('counter').textContent=s.left+' / 2 联';el('factCount').textContent=k.length+' 件';
 el('known').replaceChildren(...(k.length?k.map(id=>{const f=facts[id],d=node('details','');d.append(node('summary',f[0]+' · '+f[1]),node('p',f[2]));return d;}):[node('p','尚未收录。读到证言时，会记在这里。')]));
 el('saveState').textContent=storageOk?'进度已存于本机':'本机存储不可用';
}
el('modal').addEventListener('close',()=>{const fn=confirmAction;confirmAction=null;if(el('modal').returnValue==='accept'&&fn)fn();el('modal').returnValue='';});
el('pin').onclick=()=>ask('把书签移到这里？',['原书签在《'+scenes[s.trail[s.mark]].title+'》。移夹后只能回到现在这一页。'],()=>commit(bookmark(s),'已移动书签',false),'移到此页');
el('undo').onclick=()=>ask('撕去一联，回到书签？',['你将回到《'+scenes[s.trail[s.mark]].title+'》。这段经历从纸上撤去，记下的 '+s.learned.length+' 件证词随你保留。','可用撤回联由 '+s.left+' 减至 '+(s.left-1)+'。这联无法补回。'],()=>commit(rewind(s),'已回到书签，证词仍在'),'撕联撤回');
el('restart').onclick=()=>ask('另开一卷？',['本机的当前进度、书签和证词将被新卷替换。你会从卷首带着两联重新开始。'],()=>{commit(newCase(),'新卷已打开',false);window.scrollTo(0,0);},'重新开始');
el('guide').onclick=()=>ask('怎样读这份案卷',['选择正文下的行动，沿一条线走到结卷。卷首已夹好一枚书签，你也可以在中途移夹。','每卷有两联撤回票。撕掉一联，书上的经历回到书签，读过的证词仍在。带着别处的证词再问一次，有些人会改口。','每次操作自动保存在当前浏览器。关掉网页，下次仍从这里读起。']);
draw();if(readError){notice('旧进度无法读取，已从卷首开始');readError=false;}
