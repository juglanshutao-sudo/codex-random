import {writeFileSync} from 'node:fs';
import {acts} from '../playbill.mjs';
const line=(x,y,txt,size=3.6,weight='normal')=>`<text x="${x}" y="${y}" font-size="${size}" font-weight="${weight}">${txt}</text>`;
for(const [i,a] of acts.entries()){
 const w=a.panels.reduce((sum,p)=>sum+p.width,0),x0=(297-w)/2,base=116;
 let off=x0,top=[],holes=[],folds=[],labels=[];
 for(const [j,p] of a.panels.entries()){
   const coordinates=pts=>pts.map(([x,z])=>(x+off)+','+(base-z));
   top.push(...coordinates(p.rings[0].slice(1,-1)));
   holes.push(...p.rings.slice(1).map(r=>'M'+coordinates(r).join('L')+'Z'));
   if(j){folds.push(`<path d="M${off} ${base}v-6"/>`);labels.push(line(off-1,base+5.5,String(j),3.2));}
   labels.push(line(off+2,base+13,p.name,3.5));off+=p.width;
 }
 const outer='M'+x0+','+base+'L'+top.join('L')+'L'+off+','+base+'Z';
 const target=a.target.map((d,j)=>'折 '+(j+1)+'  '+(d>0?'+':'')+d+'°').join('　　');
 const svg=`<svg xmlns="http://www.w3.org/2000/svg" width="297mm" height="210mm" viewBox="0 0 297 210"><title>潮汐邮路 · ${a.title} · 全尺寸 A4 横向纸样</title>
 <rect width="297" height="210" fill="white"/><g font-family="Noto Sans CJK SC, Microsoft YaHei, sans-serif" fill="#172e2e">${line(17,17,'折影小剧场 / 潮汐邮路',4)}${line(17,33,'第 '+(i+1)+' 场　'+a.title,9,'bold')}${line(17,43,a.line,4)}
 ${line(17,54,'A4 横向 · 100% 实际大小 · 毫米　　先量右侧校准线。黑线剪开，蓝色虚线压折。',3.7)}
 <path d="M235 48v4m0-2h40m0-2v4" stroke="#172e2e" fill="none" stroke-width=".3"/>${line(250,46,'40 mm',3.3)}
 <g fill="none" stroke="#172e2e" stroke-width=".28" stroke-linejoin="round"><path d="${outer}"/>${holes.map(d=>'<path d="'+d+'"/>').join('')}</g><g fill="none" stroke="#446f85" stroke-width=".3" stroke-dasharray="1.2 .8">${folds.join('')}</g>${labels.join('')}
 ${line(17,145,'布台',5.5,'bold')}${line(17,154,'底边朝下，第一片从原点沿 +x。俯视折线：正角向左转，负角向右转。',3.9)}
 ${line(17,163,'甲灯从 −y 照向 +y 幕，读 x；乙灯从 −x 照向 +x 幕，读 y。纸带不能相交。',3.9)}
 ${line(17,172,'逐盏照明，灯与桌面平行，屏幕垂直。以第一片起点对准幕上原点。',3.9)}
 ${line(17,181,'近灯默认从原点退 400 mm、高 30 mm，幕向前 220 mm。网页可下载同构型的实寸叠影。',3.6)}
 <path d="M17 186h262" stroke="#aab0a3" stroke-width=".3"/>${line(17,196,'演出折角（谜底）　'+target,4.2,'bold')}</g></svg>`;
 writeFileSync(new URL('act-'+(i+1)+'.svg',import.meta.url),svg+'\n');
}
