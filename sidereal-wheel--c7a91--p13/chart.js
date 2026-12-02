/* Original constellation guides. Coordinates are supplied by the named catalog. */
(function(root){
 const R=247, d=Math.PI/180;
 const edges=[
 ['Betelgeuse','Bellatrix','Mintaka','Alnilam','Alnitak','Betelgeuse'],
 ['Mintaka','Rigel','Saiph','Alnitak'],['Dubhe','Merak','Phecda','Megrez','Dubhe'],
 ['Megrez','Alioth','Mizar','Alkaid'],['Deneb','Vega','Altair','Deneb'],
 ['Betelgeuse','Procyon','Sirius','Betelgeuse'],['Acrux','Gacrux'],['Mimosa','Gacrux'],
 ['Markab','Scheat','Alpheratz','Algenib','Markab'],['Caph','Schedar'],
 ['Castor','Pollux'],['Rigil Kentaurus','Hadar']];
 const names={Betelgeuse:'参宿四',Sirius:'天狼星',Rigel:'参宿七',Aldebaran:'毕宿五',Capella:'五车二',Vega:'织女一',Altair:'河鼓二',Deneb:'天津四',Polaris:'北极星',Arcturus:'大角星',Canopus:'老人星',Acrux:'十字架二',Antares:'心宿二',Procyon:'南河三',Spica:'角宿一',Fomalhaut:'北落师门',Pollux:'北河三',Achernar:'水委一'};
 const n=x=>Number(x.toFixed(3)), attr=p=>p.map(n).join(' '), line=(p,q,style)=>'<path d="M'+attr(p)+' L'+attr(q)+'" '+style+'/>';
 const circle=(x,y,r,style)=>'<circle cx="'+n(x)+'" cy="'+n(y)+'" r="'+n(r)+'" '+style+'/>';
 const txt=(x,y,s,style)=>'<text x="'+n(x)+'" y="'+n(y)+'" '+style+'>'+s+'</text>';
 function textStyle(size,fill,anchor='middle'){return 'font-family="Arial,sans-serif" font-size="'+size+'" fill="'+fill+'" text-anchor="'+anchor+'"';}
 function at(angle,r){return [r*Math.sin(angle*d),-r*Math.cos(angle*d)];}
 function scaled(p){return p.map(v=>v*R);}
 function horizonPath(lat){return 'M'+Sky.horizon(lat).map(p=>attr(scaled(p))).join(' L')+' Z';}
 function compass(lat,ink,print){
   return ['N','E','S','W'].map((s,i)=>{
    const p=scaled(Sky.onHorizon(lat,i*90)),r=Math.hypot(...p),k=1+(print?8:11)/r;
    return txt(p[0]*k,p[1]*k+3,s,textStyle(print?8:11,ink)+' class="compass-label" font-weight="bold"');
   }).join('');
 }
 function rim(lat,lst,print){
   let out='',sgn=Math.sign(lat),color=print?'#282822':'#e6c38b',soft=print?'#696454':'#989e84';
   for(let i=0;i<144;i++){
     const a=sgn*(i/6-lst)*15,major=(i%6===0);
     out+=line(at(a,major?269:274),at(a,280),'stroke="'+(major?color:soft)+'" stroke-width="'+(major?1.15:0.65)+'"');
     if(major) {const [x,y]=at(a,289);out+=txt(x,y+3,String(i/6).padStart(2,'0'),textStyle(9,color)+' class="hour-label"');}
   }
   return out;
 }
 function grid(lat,lst,print){
   const color=print?'#adaea4':'#527471';
   let out='';
   for(let dec=-75;dec<=75;dec+=15){
     const r=Math.hypot(...scaled(Sky.project(lat,dec,0)));
     if(r<R && r>1)out+=circle(0,0,r,'fill="none" stroke="'+color+'" opacity="'+(dec===0?0.85:0.45)+'" stroke-width="'+(dec===0?1.35:0.65)+'"');
   }
   for(let ra=0;ra<24;ra+=2) {
     const end=scaled(Sky.project(lat,Math.sign(lat)*(Math.abs(lat)-90),lst-ra));
     out+=line([0,0],end,'stroke="'+color+'" opacity=".57" stroke-width=".7"');
   }
   return out;
 }
 function field(state,print){
   const {lat,lst,stars,target}=state;
   const points=new Map(stars.map(s=>[s.name,scaled(Sky.project(lat,s.dec,lst-s.ra))]));
   let out='';
   for(const chain of edges) for(let i=1;i<chain.length;i++){
     const a=points.get(chain[i-1]),b=points.get(chain[i]);
     if(a&&b)out+=line(a,b,'stroke="'+(print?'#777c75':'#6ea5a1')+'" fill="none" opacity=".85" stroke-width="1.05"');
   }
   const occupied=[];
   for(const star of [...stars].sort((a,b)=>(a.name===target?-1:b.name===target?1:a.mag-b.mag))){
     const [x,y]=points.get(star.name);if(Math.hypot(x,y)>R+4)continue;
     const r=Math.max(.92,2.75-.49*star.mag),selected=star.name===target;
     out+=circle(x,y,r,'fill="'+(print?'#1a2424':star.mag<.8?'#ffe6ad':'#e4eae1')+'"');
     if(selected&&!print)out+=circle(x,y,7,'fill="none" stroke="#ffbd62" stroke-width="1.6"');
     const visible=print || Sky.altitude(lat,star.dec,lst-star.ra)>2;
     if(!visible||(!selected&&(print?star.mag>2.15:star.mag>1.4)))continue;
     const size=print?7.4:9.4, label=star.name, width=label.length*size*.53, dx=x+5, dy=y-5;
     if(dx+width>R||Math.hypot(dx+width,dy)>R-2)continue;
     if(!print && !selected){
       const possible=[dx+width,dy-7].map(v=>v/R);
       const radius=Math.hypot(...possible),dec=Math.sign(lat)*(90-radius*(180-Math.abs(lat)));
       const hour=Math.atan2(possible[0],Math.sign(lat)*possible[1])/d/15;
       if(Sky.altitude(lat,dec,hour)<1)continue;
     }
     if(occupied.some(([a,b,w])=>dx<a+w+3&&a<dx+width+3&&Math.abs(dy-b)<size+1))continue;
     out+=txt(dx,dy,label,textStyle(size,print?'#192928':selected?'#ffce81':'#e2e9da','start'));
     occupied.push([dx,dy,width]);
   }
   return out;
 }
 function pivot(ink){return line([-5,0],[5,0],'stroke="'+ink+'" stroke-width="1"')+line([0,-5],[0,5],'stroke="'+ink+'" stroke-width="1"')+circle(0,0,1.2,'fill="none" stroke="'+ink+'"');}
 function pointer(){return '<path d="M -4 -265 L0 -276 L4 -265 Z" fill="currentColor"/>';}
 function screen(state){
   const {lat,lst}=state,h=horizonPath(lat),sgn=Math.sign(lat);
   return '<title>恒星转盘 · 亮窗为此刻地平以上的天空</title><defs><clipPath id="win"><path d="'+h+'"/></clipPath><clipPath id="disc"><circle r="'+R+'"/></clipPath><pattern id="hatch" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(35)"><path d="M0 0V7" stroke="#48635c" opacity=".3" stroke-width="1"/></pattern></defs>'+
    circle(0,0,298,'fill="#132e31" stroke="#a98e60" stroke-width=".9"')+circle(0,0,280,'fill="#193837" stroke="#647268" stroke-width=".6"')+
    circle(0,0,262,'fill="#163333" stroke="#899582"')+circle(0,0,R,'fill="url(#hatch)" stroke="#657c70" stroke-width=".7"')+
    '<g clip-path="url(#disc)" opacity=".45">'+grid(lat,lst,false)+'</g>'+
    (Math.abs(lat)<70?txt(0,-sgn*173,'BELOW HORIZON',textStyle(8,'#819388')+' letter-spacing="2"'):'')+
    '<path d="'+h+'" fill="#204548"/><g clip-path="url(#win)">'+grid(lat,lst,false)+field(state,false)+'</g>'+
    '<path d="'+h+'" stroke="#d3ad70" fill="none" stroke-width="1.65"/>'+compass(lat,'#f1d598',false)+pivot('#d9c18a')+
    rim(lat,lst,false)+'<g color="#f6be64">'+pointer()+'</g>';
 }
 function clock(lst){const sec=Sky.wrap(Math.round(lst*3600),86400);return [Math.floor(sec/3600),Math.floor(sec%3600/60),sec%60].map(v=>String(v).padStart(2,'0')).join(':');}
 function minutesText(minutes) {
   return [Math.floor(minutes/60),minutes%60].map(v=>String(v).padStart(2,'0')).join(':');
 }
 function yearCard(state) {
   const year=new Date(state.ms).getUTCFullYear(), bases=Sky.paperYear(year,state.lon);
   const t=(x,y,s,size=3)=>txt(x,y,s,textStyle(size,'#192928','start'));
   const months='JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC'.split(' ');
   return '<rect x="14" y="222" width="182" height="42" fill="none" stroke="#7e837a" stroke-width=".3" stroke-dasharray="2 1"/>'+
     t(17,227,'KEEP THIS CARD  /  '+year+'  /  '+Math.abs(state.lon).toFixed(3)+' deg '+(state.lon<0?'W':'E')+'  /  LMST AT 00:00 UTC ON THE FIRST OF EACH MONTH',2.9)+
     bases.map((m,i)=>t(18+(i%4)*44,233+Math.floor(i/4)*5.3,months[i]+'   '+minutesText(m),3.5)).join('')+
     t(17,250,'1   Start with the month entry. Add 3 min 56 s for each day after the first.',3.1)+
     t(17,255,'2   Add the UTC clock time, then 10 s per elapsed UTC hour (round the hours to nearest).',3.1)+
     t(17,260,'3   Wrap at 24 h. Align this result to the mask pointer. Rim ticks = 10 sidereal minutes.',3.1);
 }
 function plateSVG(state,mask){
   const {lat,lst,ms,lon}=state,h=horizonPath(lat);
   const version='UTC '+new Date(ms).toISOString().replace('T',' ').slice(0,19)+'   |   '+Math.abs(lat).toFixed(3)+' deg '+(lat<0?'S':'N')+' / '+Math.abs(lon).toFixed(3)+' deg '+(lon<0?'W':'E')+'   |   LMST '+clock(lst);
   const art = mask?'<path fill-rule="evenodd" fill="#e0e0d9" d="M-262 0a262 262 0 1 0 524 0a262 262 0 1 0 -524 0Z '+h+'"/>'+circle(0,0,262,'fill="none" stroke="#222" stroke-width="1.2"')+'<path d="'+h+'" fill="none" stroke="#111" stroke-width="1.5"/>'+compass(lat,'#171d1e',true)+line([-4,-259],[0,-275],'stroke="#242424"')+line([0,-275],[4,-259],'stroke="#242424"')+pivot('#000'):
     circle(0,0,298,'fill="white" stroke="#111" stroke-width="1.3"')+circle(0,0,R,'fill="none" stroke="#888" stroke-width=".8"')+'<defs><clipPath id="inkdisk"><circle r="'+R+'"/></clipPath></defs><g clip-path="url(#inkdisk)">'+grid(lat,0,true)+field({...state,lst:0},true)+'</g>'+rim(lat,0,true)+pivot('#000');
   const desc=['Cut the outer disk and the mask outline, preserving the index tip. Cut out the sky window.',
     'Transfer the polar cross to clear film spanning the window. Fasten both crosses with a paper pin.',
     'For the UTC stamp above, align '+clock(lst)+' on the rim to the tip. Keep the year card for other dates.',
     'Rim = 10 sidereal minutes per tick. The disk uses mean positions for the printed date.'];
   const t=(x,y,s,size=3.3)=>txt(x,y,s,textStyle(size,'#202926','start'));
   return '<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297" role="img" aria-label="'+(mask?'Horizon mask':'Star disk')+'">'+
     t(15,18,'SIDEREAL WHEEL  /  PAPER EDITION',3.2)+t(15,31,mask?'02   HORIZON MASK':'01   STAR DISK',7)+t(15,40,version,2.8)+(mask?t(15,46,'Transfer the pivot to clear film before cutting the sky window. Keep the separate year card below.',2.85):'')+
     '<g data-pivot="105,137" data-unit-mm="0.295" transform="translate(105 137) scale(.295)">'+art+'</g>'+
     (mask?yearCard(state):desc.map((s,i)=>t(15,233+6*i,s,3.1)).join(''))+
     '<path d="M15 270v-3m0 1.5h50m0-1.5v3" stroke="#111" stroke-width=".35"/>'+t(69,269.7,'50 mm at 100% / A4',3.1)+t(15,283,'Hipparcos / IAU via PyEphem (MIT). North is labelled N, east E. Ideal geometric horizon.',2.8)+'</svg>';
 }
 function printHTML(state){return '<!doctype html><html lang="en"><meta charset="utf-8"><title>Sidereal wheel · print edition</title><style>@page{size:A4;margin:0}*{box-sizing:border-box}body{margin:0;background:#dadbd4}svg{display:block;background:white;margin:0 auto}svg+svg{break-before:page}@media print{body{background:white}svg{margin:0}}</style>'+plateSVG(state,false)+plateSVG(state,true)+'<!-- Data source: Hipparcos / IAU, PyEphem blob 0f02ab85331107a79917832d9f12862a13e91c41. '+root.CATALOG_LICENSE+' -->'+'</html>';}
 root.Chart={screen,printHTML,plateSVG,names,clock,minutesText};
})(globalThis);
