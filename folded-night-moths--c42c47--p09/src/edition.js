'use strict';
// Render the reader's back page once. The imposed book reuses that same page object.
for(const [id,key] of [['myTitle','title'],['myNote','note']]){
 $(id).oninput=()=>{card[key]=$(id).value;save();};
}
function wrapped(context,text,x,y,limit,leading){
 let line='';
 for(const ch of text){
   if(ch==='\n'||(line&&context.measureText(line+ch).width>limit)){
     context.fillText(line,x,y);y+=leading;line='';
   }
   if(ch!=='\n')line+=ch;
 }
 context.fillText(line,x,y);return y+leading;
}
function backPage(){
 const c=document.createElement('canvas');c.width=1480;c.height=2100;
 const t=c.getContext('2d');t.scale(2,2);t.fillStyle='white';t.fillRect(0,0,740,1050);
 const rule=(y)=>{t.strokeStyle='#a19b87';t.lineWidth=1;t.beginPath();t.moveTo(52,y);t.lineTo(688,y);t.stroke();};
 t.fillStyle='#934024';t.font='18px monospace';t.fillText('FOLD PRESS    /    FIELD CARD 07',52,71);rule(96);
 const title=card.title.trim()||'未命名的夜蛾';
 let size=55;do{t.font=size+'px "Noto Serif CJK SC",serif';size--;}while(size>17&&t.measureText(title).width>633);
 t.fillStyle='#2e3026';t.fillText(title,50,193);
 t.fillStyle='#6e6b59';t.font='16px monospace';t.fillText('PAPER '+card.seed+'     /     PRESS '+card.pressure+'%     /     FOLD '+card.angle+'°',53,231);
 t.save();t.translate(22,260);t.scale(696/600,696/600);t.beginPath();t.rect(0,0,W,H);t.clip();drawInk(t,true);t.restore();
 t.fillStyle='#934024';t.font='16px "Noto Sans CJK SC",sans-serif';t.fillText('揭纸手记',52,765);
 t.fillStyle='#2e3026';t.font='24px "Noto Serif CJK SC",serif';
 const note=(card.note.trim()||'这张纸留下了三滴墨的两种模样。').replace(/\s+/gu,' ');
 wrapped(t,note,52,809,630,37);rule(965);
 t.font='13px monospace';t.fillText('NOCTURNAL IMPRESSIONS    /    READER EDITION',52,999);t.fillText('07 / 07',622,999);
 return c;
}
async function personalBook(impose){
 const controls=[$('bookRead'),$('bookPrint')];controls.forEach(b=>b.disabled=true);$('notice').textContent='正在装订个人版…';
 try{
   const payload=JSON.stringify(card,null,2),title=card.title.trim()||'未命名的夜蛾',note=card.note,seed=card.seed,canvas=backPage();
   const response=await fetch('print/reader-a5.pdf');if(!response.ok)throw Error();
   const {PDFDocument}=PDFLib,reader=await PDFDocument.load(await response.arrayBuffer());
   const last=reader.getPage(7),w=last.getWidth(),h=last.getHeight();
   reader.removePage(7);const pg=reader.addPage([w,h]),picture=await reader.embedPng(canvas.toDataURL('image/png'));
   pg.drawImage(picture,{x:0,y:0,width:w,height:h});
   let book=reader;
   if(impose){
     book=await PDFDocument.create();const pages=await book.embedPdf(await reader.save(),[0,1,2,3,4,5,6,7]);
     const mm=72/25.4;
     for(const pair of [[7,0],[1,6],[5,2],[3,4]]){
       const side=book.addPage([297*mm,h]);
       pair.forEach((part,i)=>side.drawPage(pages[part],{x:(i*148.5+.25)*mm,y:0,width:w,height:h}));
     }
   }
   book.setTitle('对折以后，夜蛾醒了 · '+title);book.setSubject(note||'读者试印');book.setAuthor('折墨社 / 读者');
   await book.attach(new TextEncoder().encode(payload),'fold-card.json',{mimeType:'application/json',description:'Reader ink coordinates, title and note'});
   const blob=new Blob([await book.save()],{type:'application/pdf'}),url=URL.createObjectURL(blob);
   download(url,'fold-'+seed+(impose?'-booklet-A4':'-reader-A5')+'.pdf');setTimeout(()=>URL.revokeObjectURL(url),1000);
   $('notice').textContent=impose?'已导出四个 A4 印面。横向、短边翻转、实际大小双面打印。':'已导出八页 A5 阅读本。你的墨迹与手记在第八页。';
 }catch{$('notice').textContent='未能读取本地印本。请按 README 从本机 http 地址打开后重试。';}
 finally{controls.forEach(b=>b.disabled=false);}
}
$('bookRead').onclick=()=>personalBook(false);$('bookPrint').onclick=()=>personalBook(true);
