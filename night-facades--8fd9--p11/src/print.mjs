import {random,integer,moment,TIMES} from './model.mjs';
const PALETTES = [
 {sky:['#748b9c','#e3c5ab','#f3d8ad'],sun:'#f9e4af',cloud:'#efd5b9',far:'#98a3a3',back:'#7d8b8d',deep:'#465b63',wall:['#8a9b9a','#b0b1a0','#b3a896','#c9b29b','#748b8b'],accent:'#b47968',mid:'#6c7e7e',ink:'#32434b',light:'#f7db9e',road:'#abb5a4'},
 {sky:['#7fb5bb','#b8d6c7','#e8ddad'],sun:'#f7e7af',cloud:'#e3e7c9',far:'#92b4ad',back:'#789a95',deep:'#466e70',wall:['#e1bf89','#c3c4a4','#c88e6f','#8db3a1','#ddad82'],accent:'#aa6452',mid:'#879277',ink:'#314b4b',light:'#f3d3a0',road:'#adb8a0'},
 {sky:['#b35c67','#e98d70','#f7c182'],sun:'#ffe0a0',cloud:'#f8b187',far:'#cd8b7d',back:'#ae7675',deep:'#795c65',wall:['#cc967b','#ab7d76','#d3a280','#9f7775','#b39283'],accent:'#a6534f',mid:'#8a6970',ink:'#403e4c',light:'#ffda90',road:'#a68b84'},
 {sky:['#15223b','#34485e','#63777d'],sun:'#e9dbad',cloud:'#798995',far:'#536779',back:'#465d70',deep:'#384759',wall:['#475966','#586976','#5b606f','#4b5269','#64727a'],accent:'#665666',mid:'#526373',ink:'#242c43',light:'#f6ca87',road:'#596778'},
];
export const escapeXml = value=>String(value).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&apos;'}[c]));
const R=(x,y,w,h,fill,extra='')=>`<rect x="${x}" y="${y}" width="${Math.max(0,w)}" height="${Math.max(0,h)}" fill="${fill}" ${extra}/>`;
const P=(d,fill,extra='')=>`<path d="${d}" fill="${fill}" ${extra}/>`;
const L=(d,stroke,width=1,extra='')=>P(d,'none',`stroke="${stroke}" stroke-width="${width}" ${extra}`);
const C=(x,y,r,fill)=>`<circle cx="${x}" cy="${y}" r="${r}" fill="${fill}"/>`;
const T=(x,y,txt,size,fill,extra='')=>`<text x="${x}" y="${y}" fill="${fill}" font-size="${size}" ${extra}>${escapeXml(txt)}</text>`;
const repeat=(n,draw)=>Array.from({length:n},(_,i)=>draw(i)).join('');
const group=(x,y,content)=>`<g transform="translate(${x.toFixed(1)} ${y.toFixed(1)})">${content}</g>`;
function definitions(id,p) {
 const r=random('impression-grain');
 let grain='';for(let i=0;i<210;i++){const x=(r()*60).toFixed(1), y=(r()*60).toFixed(1);grain+=`M${x} ${y}l${(r()*1.2+.25).toFixed(1)} -.2`;}
 return `<defs><linearGradient id="${id}-sky" x2="0" y2="1" gradientUnits="objectBoundingBox"><stop stop-color="${p.sky[0]}"/><stop offset=".56" stop-color="${p.sky[1]}"/><stop offset="1" stop-color="${p.sky[2]}"/></linearGradient><pattern id="${id}-grain" width="60" height="60" patternUnits="userSpaceOnUse">${L(grain,'#f9e2ba',.7,'opacity=".43"')}</pattern><pattern id="${id}-hatch" width="7" height="7" patternUnits="userSpaceOnUse">${L('M-2 2l4 -4M0 7l7 -7M5 9l4 -4',p.ink,.8,'opacity=".40"')}</pattern><pattern id="${id}-brick" width="23" height="12" patternUnits="userSpaceOnUse">${L('M0 0h23m-6 0v2m-13 4h12m-9 0v3',p.ink,.7,'opacity=".35"')}</pattern></defs>`;
}
function horizon(seed,t,p,id){
 const r=random(seed+'/air');let out=R(0,0,1240,440,`url(#${id}-sky)`,'data-paper="street"');
 const sx=[184,818,889,1000][t], sy=[113,61,104,59][t], sr=[43,41,52,20][t];out+=C(sx,sy,sr,p.sun);
 if(t===3){out+=C(sx+6,sy-4,18,p.sky[0]);out+=repeat(64,()=>C(1240*r(),r()*164,.4+r()*.8,p.sun));}
 // Thin broken bands drag horizontally across the inked sky.
 for(let k=0;k<24;k++){const x=integer(r,-250,1230),y=integer(r,12,146),w=integer(r,54,320),h=integer(r,2,10);out+=P(`M${x} ${y}q${w*.2} ${-h*.4} ${w*.32} -1q${w*.22} ${-h} ${w*.41} -2l${w*.27} 3q${-w*.4} ${h*.35} ${-w*.63} 1z`,p.cloud,`opacity="${t===3?.15:.42}"`);}
 const coast=(y,variance,col,step)=>{let d=`M-40 350V${y}`;for(let x=-40;x<=1300;x+=step)d+=`L${x} ${y-integer(r,0,variance)}`;return P(d+'V350Z',col);};
 out+=coast(219,54,p.far,44)+coast(238,54,p.back,38);
 for(let x=-15;x<1270;){const w=integer(r,18,64),y=integer(r,163,247);out+=R(x,y,w,310-y,p.back)+R(x+5,y-3,w-8,3,p.back);if(r()>.6)out+=R(x+w*.6,y-9,3,9,p.back);if(r()>.7)out+=repeat(3,k=>R(x+3+k*7,y+8,2,6,p.far));x+=w+integer(r,1,7);}
 // The old water tower and dock crane sit on the distant quay.
 const wt=248+integer(r,-42,42);out+=group(wt,122,L('M-17 7l-8 87m40 -88l10 88M-21 50l43 28m-43 0l41 -29',p.deep,3)+P('M-27 -8l27 -12l28 12v3h-55z',p.deep)+R(-24,-5,49,31,p.deep)+L('M-22 2h45m-45 17h45',p.back,2)+L('M0 -20v-7',p.deep,2));
 const crane=635+integer(r,-55,45);out+=group(crane,122,L('M0 101V0m0 5l-54 16l14 -10l41 -14l68 1l-4 5H1m-47 13l8 -8l7 5l10 -10l8 5l10 -10M62 0v39m-2 0q2 5 5 0M-4 100l8 -90',p.deep,1.6));
 out+=group(1060+integer(r,-30,35),122,R(-8,0,17,68,p.deep)+P('M-14 2l3 -7h3v-10l7 -8l7 8v10h4l4 7z',p.deep)+L('M0 -23v-7',p.deep,1.2));
 for(let i=0;i<13;i++){const x=113+r()*146,y=45+r()*62,s=.45+r()*.8;out+=`<g transform="translate(${x} ${y}) scale(${s})">${L('M-6 -2q4 -.7 6 2q3 -3 6 -3',p.ink,1.6)}</g>`;}
 return out;
}
function roofline(b,p,id,r){
 const w=b.w,y=b.roof, ink=p.ink,wall=p.wall[b.ink];let s='';
 if(b.style==='mansard'){
  const roof=`M-3 0L12 -25H${w-12}L${w+3} 0Z`;s+=P(roof,ink)+P(roof,`url(#${id}-grain)`);
  for(let i=0;i<3;i++){const a=w*(i+1)/4;s+=P(`M${a-10} -4v-12l10 -8l10 8v12z`,wall)+R(a-4,-15,8,10,ink);}
 }else if(b.style==='steps'){
  s+=P(`M-2 0v-7h${w*.22}v-5h${w*.13}v-6h${w*.30}v6h${w*.13}v5h${w*.22}v7z`,wall)+L(`M-2 -7h${w*.22}v-5h${w*.13}v-6h${w*.30}v6h${w*.13}v5h${w*.22}`,ink,2.8);
 }else if(b.style==='gable'||b.style==='pediment'){
  const h=b.style==='gable'?35:19;s+=P(`M-6 0l${w*.5+6} ${-h}l${w*.5+6} ${h}Z`,wall)+L(`M-6 0l${w*.5+6} ${-h}l${w*.5+6} ${h}`,ink,4)+C(w*.5,-h*.38,h*.15,ink)+L(`M6 -1l${w*.5-6} ${-h+10}l${w*.5-6} ${h-10}`,ink,1);
 }else s+=R(-4,-9,w+8,9,ink)+R(-1,-7,w+2,2,wall);
 s+=R(-4,0,w+8,4,ink)+R(-1,4,w+2,2,p.wall[(b.ink+2)%5]);
 const stack=integer(r,10,Math.floor(w-20));const stackH=integer(r,15,29);s+=R(stack,-stackH,7,stackH,ink)+R(stack-2,-stackH-2,11,4,ink);
 if(b.feature===1||b.feature===3){const a=w*.68;s+=L(`M${a} 0v-48m-16 12l33 -5m-30 13l25 -4m-20 -7v-8m8 7v-8m8 6v-8`,ink,1.4);}
 return group(b.x,y,s);
}
function objectMark(m,lit,p){
 const c=lit?p.ink:p.mid;
 switch(m.mark){
  case '书': return R(-6,0,9,2,c)+R(-5,-2,8,2,c)+R(-4,-4,9,2,c);
  case '花':return P('M-5 0h6l-1 4h-4z',c)+L('M-2 1v-9m0 7q-6 -1 -5 -6q5 1 5 6m1 -3q0 -5 4 -6q1 5 -4 6',c,1);
  case '琴':return P('M-1 -4v-5h1v7q4 3 2 5q-3 3 -6 -1q-1 -3 3 -6z',c);
  case '麦':return P('M-7 2q1 -6 6 -5q5 -4 8 5z',c);
  case '帆':return P('M-6 2h13l-3 3h-8zm6 -11v10h6z',c);
  case '相':return R(-6,-3,9,6,c)+R(-4,-5,4,2,c)+C(-1,0,1,lit?p.light:p.deep);
  case '网':return L('M-5 -6l10 5m-10 -2l8 5m-5 -9l-3 7m6 -6l-3 7',c,1.1);
  default:return R(-6,0,11,2,c)+L('M-3 0l3 -5l3 5',c,1.2);
 }
}
function windowArt(room,t,p,interactive){
 const m=moment(room,t),w=room.w,h=room.h,left=-w/2,ink=p.ink;
 let s=R(left-2,-2,w+4,h+5,ink)+R(left,0,w,h,m.lit?p.light:p.deep);
 s+=P(`M${left} 0h${w*(.22+room.curtain*.074)}l${-w*.13} ${h*.63}l${-w*.10} ${h*.37}h-1z`,m.lit?p.accent:p.mid);
 if(room.curtain===4)s+=R(left,0,w,h*.30,p.mid);
 s+=group(1,h-5,objectMark(m,m.lit,p))+L(`M0 0v${h}M${left} ${h*.34}h${w}`,ink,1.45)+R(left-4,h+1,w+8,2.5,p.mid);
 const title=`${room.number}号 ${room.floor}楼${room.unit}室 · ${m.name}`;
 return `<g transform="translate(${room.x.toFixed(1)} ${room.y})" ${interactive?`class="apartment" data-room="${room.id}" role="button" aria-label="${title}"`:''}>${interactive?`<title>${title}</title>`:''}${s}${interactive?R(left-5,-4,w+10,h+9,'transparent','class="window-hit"'):''}</g>`;
}
function storefront(b,p,r){
 const w=b.w,ink=p.ink;let s=R(0,0,w,46,ink)+R(4,1,w-8,11,p.accent)+L(`M5 2h${w-10}`,p.light,.75);
 s+=T(w*.5,10,b.sign,7.8,p.light,'font-family="serif" text-anchor="middle" letter-spacing="3.5"');
 s+=R(8,16,w*.43,25,p.mid)+R(w*.54,15,w*.19,30,p.wall[b.ink])+R(w*.57,18,w*.12,18,p.deep)+R(w*.77,16,w*.18,25,p.mid);
 s+=L(`M11 36l15 -16m-8 15l11 -12m${w*.60-18} 11l9 -10`,p.wall[(b.ink+2)%5],1.5);
 if(b.trim===0){s+=P(`M3 11h${w-6}l4 9h-${w+2}z`,p.wall[b.ink]);for(let i=0;i<11;i++)s+=P(`M${i*w/11+3} 11h${w/22}l2 9h-${w/22+1}z`,p.accent);s+=L(`M-1 20h${w+2}`,ink,2);}
 else if(b.trim===1){s+=L(`M2 14h${w-4}`,p.light,1.25)+R(w*.17,18,2,24,ink)+R(w*.32,18,2,24,ink);}
 if(r()>.5)s+=P(`M${w*.83} 42l4 -12h8l4 12z`,ink)+L(`M${w*.83+5} 33h6m-7 3h7`,p.light,.7);
 return group(b.x,344,s);
}
function facades(city,t,p,id,interactive){
 let out='';const r=random(city.seed+'/building-detail');for(const b of city.buildings){const {x,w,roof}=b,ink=p.ink;
 out+=R(x,roof,w,388-roof,p.wall[b.ink])+R(x,roof,w,344-roof,`url(#${id}-brick)`)+R(x+w-8,roof,8,344-roof,p.mid)+R(x+w-8,roof,8,344-roof,`url(#${id}-hatch)`);
 out+=L(`M${x+4} ${roof+6}V343m${w-13} 0v-${341-roof}`,ink,1.6);
 for(let j=1;j<b.floors;j++){const y=roof+7+b.floorH*j;out+=L(`M${x+3} ${y}h${w-7}`,p.mid,2);}
 out+=roofline(b,p,id,r)+storefront(b,p,r);
 for(const room of b.rooms)out+=windowArt(room,t,p,interactive);
 if(b.feature===2){const sx=x+7;out+=L(`M${sx-2} ${roof+29}h-13v39h13z`,ink,2)+R(sx-13,roof+29,11,38,p.accent)+T(sx-7,roof+41,'旅',8,p.light,'text-anchor="middle"')+T(sx-7,roof+55,'館',8,p.light,'text-anchor="middle"');}
 }return out;
}
function foreground(seed,t,p,id){
 const ink=p.ink,r=random(seed+'/quay');let s=R(0,389,1240,53,p.road)+L('M0 390h1240m-1240 4h1240',ink,2);
 for(let i=0;i<88;i++){const x=1240*r(),y=398+r()*40;s+=L(`M${x} ${y}l${5+r()*45} -.3`,p.deep,.7,'opacity=".65"');}
 // Utility poles and suspended cables run across the neighbourhood in a second depth plane.
 const pole=146+integer(r,-40,30),p2=1020+integer(r,-35,30);s+=L(`M-40 141Q${pole-52} 181 ${pole} 158Q${(pole+p2)/2} 281 ${p2} 157Q1138 197 1270 174M-40 148Q${pole-42} 191 ${pole} 165Q${(pole+p2)/2} 294 ${p2} 164Q1148 202 1270 181`,ink,1.45);
 for(const [x,y] of [[pole,155],[p2,155]])s+=group(x,y,P('M-1 0h3l4 238h-9z',ink)+L('M-12 5h27m-25 -4v6m6 -9v8m13 -6v6m4 -9v9',ink,2));
 // Original silhouette language: lamps, bicycle, handrails, mooring rings.
 for(const x of [385,878])s+=group(x,392,P('M-4 0h8l-2 -6h-1v-54h-2v54z',ink)+L('M0 -60q0 -9 10 -8l5 3',ink,2)+P('M10 -66h10l2 4H8z',ink)+R(10,-62,10,2,t>=2?p.light:p.mid));
 for(const x of [212,683])s+=group(x,388,L('M-8 -3l5 -8l5 8h-10l9 -7l5 7m-4 -10l4 10m-4 -10h5m-12 1h5',ink,1.2)+`<g fill="none" stroke="${ink}" stroke-width="1.3"><circle cx="-8" cy="-3" r="5"/><circle cx="7" cy="-3" r="5"/></g>`);
 s+=P('M0 422l1240 -2v20H0z',p.deep)+L('M0 424l1240 -2',p.wall[1],2);
 for(let i=-1;i<14;i++){const x=i*109+34;s+=L(`M${x} 411q54 25 109 -.5`,ink,1.8)+P(`M${x-3} 424l1 -15h-2v-3h8v3h-2l2 15z`,ink);}
 s+=R(0,0,1240,440,`url(#${id}-grain)`,'pointer-events="none"');return s;
}
export function scene(city,t,id,interactive=false){
 const p=PALETTES[t];return definitions(id,p)+horizon(city.seed,t,p,id)+facades(city,t,p,id,interactive)+`<g pointer-events="none">${foreground(city.seed,t,p,id)}</g>`;
}
export function edition(city,state,prefix='export'){
 const w=1280,ph=505,h=98+ph*state.frames.length;
 const header=T(26,47,city.seed,30,'#252b31','font-family="serif"')+T(1254,43,`AFTERLIGHT PRESS   /   Nº ${city.number}`,15,'#49494a','font-family="monospace" text-anchor="end"');
 return `<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}"><title>${escapeXml(city.seed)} · 窗后城</title><metadata id="afterlight-edition">${escapeXml(JSON.stringify(state))}</metadata>${R(0,0,w,h,'#eee5d4')}${header}${state.frames.map((t,i)=>{const y=70+i*ph;return `<svg x="20" y="${y}" width="1240" height="440" viewBox="0 0 1240 440">${scene(city,t,prefix+t)}</svg>`+T(24,y+465,`${TIMES[t].roman}　${TIMES[t].name}　${TIMES[t].time}`,16,'#32323a','font-family="serif"')+T(1254,y+465,TIMES[t].en,12,'#514d4a','font-family="monospace" text-anchor="end"');}).join('')}</svg>`;
}

// A second printing plate, seen from the sill. The window's trade and furnishings
// stay fixed. Daily changes affect the practical light, the person and small work marks.
function workbench(mark,p,t,lit){
 const ink=p.ink, detail=lit?p.light:p.wall[0];
 switch(mark){
 case '琴':return P('M-17 0q-9 -7 -1 -16q4 -6 1 -10q-6 -5 0 -11l5 1v-23h4v22l5 -1q6 6 0 12q-4 4 0 10q9 9 -1 16z',ink)+L('M-10 -55v48m-5 -6h8m-11 -9q3 3 1 6m10 -6q-2 2 -1 6',detail,1)+L('M6 0l10 -52',ink,2);
 case '麦':return P('M-26 -2q1 -13 14 -16q12 -9 26 -3q9 2 12 19z',ink)+L('M-13 -12l4 -5m3 3l5 -6m3 6l5 -6m1 7l6 -4',detail,1.5)+P('M9 -4q8 -13 17 -11q7 2 8 11z',ink)+L('M19 -10l5 -3',detail,1.5);
 case '图':return P('M-26 -3l8 -41l47 3l-10 40z',ink)+P('M-22 -6l7 -34l39 2l-8 33z',detail)+L('M-16 -12q8 -7 5 -11q6 1 9 -8l11 -3m-9 21l4 -7l9 -2',ink,1.6)+L(`M-19 -8l${20+t*4} -24`,p.accent,2)+L('M-24 0l9 -2m28 1l7 1',ink,3);
 case '花':return P('M-16 -12h23l-3 12h-16z',ink)+L('M-5 -10q2 -14 -2 -34m4 24l11 -17m-13 9l-12 -10',ink,2.2)+P('M-8 -39q-11 -3 -8 -11q8 0 8 11m1 7q-12 1 -15 -8q11 -2 15 8m4 4q2 -10 14 -12q1 8 -14 12m-3 -15q-1 -10 6 -15q6 8 -6 15z',ink)+R(13,-10,12,10,ink)+L('M25 -8q10 0 0 6',ink,2);
 case '相':return R(-20,-28,35,19,ink)+R(-13,-33,13,5,ink)+C(4,-19,7,detail)+C(4,-19,5,ink)+L('M-5 -9v9m0 -9l-9 9m9 -9l10 9',ink,2)+L('M-31 -49q30 7 63 0',ink,1.3)+repeat(3,i=>group(-19+i*18,-48,R(0,0,12,16,ink)+R(2,2,8,10,i===t?p.accent:p.mid)));
 case '网':return P('M-26 -40l45 -6l5 34l-39 9z',p.mid)+repeat(6,i=>L(`M${-24+7*i} ${-39-i}l9 34`,ink,1.2))+repeat(6,i=>L(`M${-24+i*1.5} ${-39+i*6}l41 -6`,ink,1.15))+L('M-26 -40l45 -6l5 34l-39 9z',ink,2)+P('M14 -3l9 -8l10 2l-9 7z',ink);
 case '书':return R(-22,-6,44,6,ink)+R(-18,-12,39,5,ink)+R(-24,-17,39,4,ink)+P('M-15 -19q8 -5 16 -2q8 -4 18 -2l-3 5l-15 1l-16 1z',ink)+L('M6 -2h13m-33 -8h23m-25 -6h10',detail,1)+R(23,-30,3,30,ink)+L('M15 -27h18m-8 -5v2',ink,2);
 default:return P('M-26 -12h50l-9 11h-31z',ink)+P('M-3 -49v35h-20zM0 -45l21 30H0z',ink)+L('M-2 -51v41m-17 6h31',detail,1.1);
 }
}
export function interior(city,room,t,id){
 const m=moment(room,t),p=PALETTES[t],lit=m.lit;
 const r=random(`${city.seed}/${room.id}/interior`),mirror=r()>.5;
 const wall=lit?[p.light,'#f1d49b','#f3bf84','#daa66f'][t]:[p.wall[0],p.wall[2],p.mid,p.deep][t];
 let s=definitions(id,p)+R(0,0,304,160,wall);
 s+=R(1,0,302,159,`url(#${id}-brick)`,'opacity=".42"');
 const ray=lit?P('M209 39l-82 103h174l-64 -103z','#ffe9ad','opacity=".32"'):P('M32 4l45 0l125 145h-59z',p.sky[1],'opacity=".27"');
 let content=ray;
 // A dated print and a clock are room-specific anchors between impressions.
 const printX=81+Math.floor(r()*12);content+=R(printX,28,40,39,p.mid)+R(printX+3,31,34,32,p.wall[2])+P(`M${printX+5} 58l10 -16l8 12l7 -8l5 12z`,p.deep)+C(printX+27,37,3,p.light);
 const [hour,minute]=TIMES[t].time.split(':').map(Number);
 const hand=(units,period,length)=>{const a=units/period*2*Math.PI;return `M0 0l${(Math.sin(a)*length).toFixed(2)} ${(-Math.cos(a)*length).toFixed(2)}`;};
 const face=C(0,0,12,p.ink)+C(0,0,10,lit?p.light:p.wall[0])+L(hand(hour+minute/60,12,5.7)+hand(minute,60,8.2),p.ink,1.6);
 content+=group(158,36,mirror?`<g transform="scale(-1 1)">${face}</g>`:face);
 content+=L('M223 0v23',p.ink,2)+P('M212 26q11 -13 22 0l6 9h-34z',p.ink)+R(208,35,30,2,lit?p.light:p.mid);
 // Frame curtains and pot profile are determined by the same room seed every time.
 const curtain=16+room.curtain*4;content+=P(`M0 0h${curtain+15}q-3 41 -17 63l6 66h-26z`,p.accent)+L(`M8 0q4 40 11 61m9 -61q-3 36 -9 61m0 3l6 58`,p.mid,1.6);
 let table=group(209,119,workbench(m.mark,p,t,lit));
 if(lit){const x=70+Math.floor(r()*18)+t*3,y=98+(t%2)*3;content+=group(x,y,P('M-12 -6q-2 -12 4 -18q7 -7 15 -2q5 3 4 9l-3 1v6l-4 4l2 5l6 4q9 12 12 23h-43q-2 -22 7 -32z',p.ink)+L(`M8 4q9 8 15 10l${10+t*3} -3`,p.ink,4)+L('M-9 -19q4 -9 14 -7',p.mid,1.8));}
 content+=R(44,119,204,6,p.ink)+P('M51 125h7l-3 27h-3zm185 0h6l1 27h-3z',p.ink)+L('M71 131h37m-32 1l-5 20m33 -20l4 20',p.ink,3)+table;
 if(room.pot)content+=group(271,143,P('M-7 -10H7L4 0h-8z',p.ink)+L('M0 -9v-21m0 13q-9 -1 -10 -9q9 0 10 9m0 -4q1 -9 9 -11q1 8 -9 11',p.ink,1.5));
 s+=mirror?`<g transform="translate(304 0) scale(-1 1)">${content}</g>`:content;
 s+=R(0,0,304,6,p.ink)+R(0,0,7,160,p.ink)+R(297,0,7,160,p.ink)+R(0,142,304,10,p.ink)+R(0,152,304,8,p.mid)+L('M0 154h304',p.wall[0],1.5)+R(0,0,304,160,`url(#${id}-grain)`,'pointer-events="none"');return s;
}
export function journalEdition(city,state,room){
 const paper='#eee5d4',ink='#303a34',dim='#5f6055';
 const settings={...state,room:room.id,kind:'window-journal'};
 const label=`${room.number} 号 · ${room.floor} 楼 ${room.unit} 室`,name=moment(room,0).name;
 const title=T(32,53,`${name}的窗`,35,ink,'font-family="serif"')+T(966,38,'WINDOW JOURNAL  /  AFTERLIGHT PRESS',13,dim,'font-family="monospace" text-anchor="end"')+T(966,59,`Nº ${city.number} · ${label}`,15,dim,'font-family="sans-serif" text-anchor="end"');
 const crop=Math.max(75,Math.min(220,room.y-95));
 const locator=`<svg x="32" y="84" width="936" height="151" viewBox="0 ${crop} 1240 200" preserveAspectRatio="xMidYMid meet">${scene(city,state.time,'locator')}<g data-location="${room.id}">${R(room.x-room.w/2-5,room.y-5,room.w+10,room.h+10,'none','stroke="#252b27" stroke-width="6"')}${R(room.x-room.w/2-5,room.y-5,room.w+10,room.h+10,'none','stroke="#fff4c2" stroke-width="2.5"')}</g></svg>`;
 const blocks=TIMES.map((v,i)=>{const x=i%2?512:32,y=i<2?289:624,m=moment(room,i);return `<g data-impression="${i}"><svg x="${x}" y="${y}" width="456" height="240" viewBox="0 0 304 160">${interior(city,room,i,'journal'+i)}</svg>`+T(x,y+264,`${v.roman}　${v.name}　${v.time}`,18,ink,'font-family="serif"')+T(x+456,y+264,m.lit?'亮灯':'熄灯',14,dim,'text-anchor="end"')+T(x,y+293,m.story,16,ink,'font-family="sans-serif"')+'</g>';}).join('');
 return `<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="960" viewBox="0 0 1000 960"><title>${escapeXml(city.seed)} · ${name}的窗</title><metadata id="afterlight-edition">${escapeXml(JSON.stringify(settings))}</metadata>${R(0,0,1000,960,paper)}${title}${locator}${T(32,256,city.seed,18,ink,'font-family="serif"')}${T(966,256,`街区定位　${TIMES[state.time].name} ${TIMES[state.time].time}`,14,dim,'text-anchor="end"')}${blocks}</svg>`;
}
