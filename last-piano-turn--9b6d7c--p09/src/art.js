"use strict";
// Original ink drawings in local coordinates. Props recur in the program and on stage.
const StageArt=(()=>{
  const path=(d,attrs="")=>'<path d="'+d+'" '+attrs+'/>';
  const seg=(x,y,X,Y)=>path('M'+x+' '+y+'L'+X+' '+Y);
  const circle=(x,y,r,fill="none")=>'<circle cx="'+x+'" cy="'+y+'" r="'+r+'" fill="'+fill+'"/>';
  const pen="#632b3d", paper="#f0dfbe", gold="#ac7756";
  function rose() {
    let out=path("M54 83Q50 55 38 33M53 79Q66 56 74 42M53 74Q46 53 48 35",'fill="none" stroke-width="2.5"');
    out+=path("M49 60Q29 60 25 46Q41 43 49 60ZM56 66Q62 47 77 48Q73 61 56 66Z",'fill="#677052"');
    for(const [x,y,s] of [[38,27,1],[51,32,.75],[75,35,.65]]) {
      out+='<g transform="translate('+x+' '+y+') scale('+s+')">'+path("M-13 0Q-20 -10 -10 -14Q-9 -20 -1 -17Q9 -20 12 -11Q21 -7 13 3Q10 12 -2 12Q-11 13 -13 0Z",'fill="#af514f"')+path("M-13 -7Q-6 -9 -3 -1Q4 9 13 -3M-8 -14Q-4 -8 4 -10Q13 -10 9 -4M-10 6Q0 7 3 -2Q1 -7 -3 -6Q-6 -2 -2 0",'fill="none"')+'</g>';
    }
    return out+path("M49 70Q35 65 37 72Q39 79 51 73Q68 85 67 75Q65 69 52 72L45 88L51 83L58 89L55 74",'fill="#c28a67"');
  }
  function stand() {
    let out=path("M49 49L50 79L31 89M50 79L69 89M50 79L49 91M17 25L76 17L80 49L22 58Z",'fill="#ad8065"');
    out+=path("M20 23Q37 13 48 20Q62 10 75 14L78 44Q64 40 51 50Q34 45 25 53Z",'fill="#f7e9cd"');
    for(let i=0;i<5;i++)out+=path('M25 '+(27+i*3)+'Q37 '+(21+i*3)+' 46 '+(24+i*3)+'M53 '+(22+i*3)+'L72 '+(17+i*3),'fill="none" stroke-width=".7"');
    return out+path("M32 34v-7l6 -2v7M58 28v-6l7 -1v6",'fill="none"');
  }
  function curtain() {
    let out=path("M14 10H83Q85 40 60 55L66 86Q46 95 40 82L48 56Q21 45 14 10Z",'fill="#945154"');
    for(let i=0;i<9;i++)out+=path('M'+(15+i*8)+' 11 Q'+(20+i*7)+' 39 '+(48+i)+' 54M'+(48+i)+' 59Q'+(46+i)+' 74 '+(41+i*3)+' 84','fill="none"');
    return out+path("M45 54L62 50L63 55L46 60ZM61 55Q76 68 68 77L71 83L62 83L65 75Q72 65 60 58",'fill="#daa05d"');
  }
  function roadcase() {
    let out=path("M13 35L55 21L86 34L45 50Z M13 35V67L45 84V50Z M45 50L86 34V67L45 84Z",'fill="#b48668"');
    out+=path("M13 43L45 59L86 42M49 52L54 50V57L49 59Z M76 43L80 42V48L76 50Z M55 65L70 59V65L55 71Z",'fill="#edd9b4"');
    for(let i=0;i<8;i++)out+=seg(16+i*3,50+i*1.35,16+i*3,65+i*1.35);
    return out+circle(22,75,4,pen)+circle(49,83,4,pen)+circle(81,71,4,pen);
  }
  function lamp() {
    let out=path("M45 50L46 79L28 90H68L51 79L52 50",'fill="#aa8063"');
    out+=path("M42 48V37Q28 19 42 13Q55 4 61 18Q66 25 56 37V48ZM41 47H56V53H41Z",'fill="#e7b96d"');
    out+=path("M46 40L44 28L49 32L53 27L51 40M37 18Q42 10 54 15M42 43H55",'fill="none"');
    for(let a=0;a<11;a++){const th=(a*24-210)*Math.PI/180;out+=seg(49+18*Math.cos(th),25+18*Math.sin(th),49+26*Math.cos(th),25+26*Math.sin(th));}
    return out;
  }
  function finalScene(){
    return '<g transform="translate(-22 -1) scale(.98)">'+piano()+'</g>'+
      '<g transform="translate(53 2) scale(.97)">'+lamp()+'</g>'+
      '<g transform="translate(3 10) scale(.22)">'+rose()+'</g>';
  }
  function piano(){
    let out=path("M3 28Q3 20 14 21H47Q61 21 65 33Q69 41 82 41H93V76H3Z",'fill="#482537"');
    out+=path("M9 26H39Q55 24 61 33M7 68H90V76H7Z",'stroke="#ddc8a5" fill="#ead9b9"');
    for(let i=0;i<13;i++)out+=seg(9+i*6,69,9+i*6,75);
    return out+path("M9 78V91H14L16 78M79 78L81 91H86V78",'fill="#482537"');
  }
  const props={rose,stand,curtain,case:roadcase,lamp,piano:finalScene};
  function drawing(kind){return '<g stroke="'+pen+'" stroke-width="1.6" stroke-linejoin="round" stroke-linecap="round">'+props[kind]()+'</g>'}
  function plate(kind){
    let etch="";
    for(let i=0;i<39;i++){const y=18+i*3.9;etch+=path('M10 '+y+'Q75 '+(y-10)+' 140 '+y+'T272 '+(y+3),'fill="none" stroke="'+gold+'" stroke-width="'+(i%4===0?.6:.35)+'"');}
    let pleats='';
    for(let i=0;i<8;i++){pleats+=path('M'+(12+i*5)+' 12Q'+(24+i*4)+' 46 25 78L'+(14+i*2)+' 132','fill="none" stroke="#be8c76" stroke-width=".85"');}
    return '<svg viewBox="0 0 280 174" aria-hidden="true"><defs><clipPath id="arch-'+kind+'"><path d="M10 138V34Q140 -10 270 34V138Q140 174 10 138Z"/></clipPath></defs><g clip-path="url(#arch-'+kind+')"><rect width="280" height="174" fill="'+paper+'"/>'+etch+
      '<g fill="#74434a"><path d="M0 2H78Q65 53 25 78L36 161H0Z"/><path d="M280 2H209Q222 50 255 78L245 161H280Z"/></g>'+pleats+'<g transform="translate(280) scale(-1 1)">'+pleats+'</g>'+
      '<path d="M19 76L34 72M246 72L261 76" stroke="#e7b775" stroke-width="4"/>'+
      '<ellipse cx="143" cy="132" rx="61" ry="5" fill="#c4a889"/><g transform="translate(79 16) scale(1.23)">'+drawing(kind)+'</g></g>'+
      '<path d="M10 138V34Q140 -10 270 34V138Q140 174 10 138Z" stroke="'+pen+'" stroke-width="1.9" fill="none"/><path d="M5 141V31Q140 -16 275 31V141Q140 181 5 141Z" stroke="'+pen+'" stroke-width=".7" fill="none"/></svg>';
  }
  return {drawing,plate};
})();
