// Render four different workbench arrangements using the actual example.
const fs=require('node:fs'),p=require('node:path');
const {compile}=require('../engine'),{shape}=require('../drawing');
const root=p.resolve(__dirname,'..');
const m=compile(fs.readFileSync(p.join(root,'examples/tideflower.picot'),'utf8'));
const chart=(x,y,w,h)=>shape(m,1).replace('<svg ','<svg x="'+x+'" y="'+y+'" width="'+w+'" height="'+h+'" ');
const box=(x,y,w,h,fill='#f7f5eb')=>'<rect x="'+x+'" y="'+y+'" width="'+w+'" height="'+h+'" rx="4" stroke="#bcc7b7" fill="'+fill+'"/>';
const text=(x,y,t,size=10)=>'<text x="'+x+'" y="'+y+'" font-size="'+size+'">'+t+'</text>';
const ledger=(x,y)=>['#1 环 A0 · 正面','#2 RW · 翻面','#3 链 C0 · 反面','#4 RW · 翻面','#5 环 A1 → A0.right'].map((v,i)=>text(x,y+18*i,v)).join('');
function tile(x,y,name,body){return '<g transform="translate('+x+' '+y+')">'+text(3,20,name,17)+box(0,34,440,205)+body+'</g>';}
let out=tile(20,10,'A　并排核对台',box(9,44,257,186)+chart(20,48,235,177)+box(273,44,157,186,'#e8ecdf')+text(283,67,'逐步施工',14)+ledger(283,91));
out+=tile(485,10,'B　通栏印样',chart(18,43,403,140)+box(12,190,416,36,'#e8ecdf')+text(23,212,'#1 A0 环      #2 RW      #3 C0 链      #4 RW      #5 A1 环',12));
out+=tile(20,275,'C　源稿校对',box(9,44,252,186,'#e8ecdf')+text(20,65,'记谱源稿',14)+['R A0 0 -62 0 -152 47 :','3 -left 3 -lobe 3 -tip …','RW','C C0 0 -62 12 -20 …','RW'].map((s,i)=>text(20,90+i*19,s)).join('')+chart(268,62,161,142)+text(281,217,'#1 环 A0 · 正面'));
out+=tile(485,275,'D　接点溯源表',box(10,44,420,108,'#e8ecdf')+text(19,65,'使用事件   →   耳圈来源',14)+text(20,87,'A1 使用 A0.right → A0 第 15 双针后')+text(20,107,'A2 使用 A1.right → A1 第 15 双针后')+text(20,127,'A3 使用 A2.right → A2 第 15 双针后')+chart(15,154,110,80)+text(131,188,'#5 环 A1  ·  正面')+text(131,209,'3 +A0.right 3 -lobe …'));
fs.writeFileSync(p.join(root,'evidence/design-options.svg'),'<svg xmlns="http://www.w3.org/2000/svg" width="950" height="540" font-family="Arial,Noto Sans CJK SC,sans-serif" fill="#193e32"><rect width="100%" height="100%" fill="#f1f1e5"/>'+out+'</svg>');
