'use strict';
module.exports=function evidenceArt(Rim,Art){
 const files={};
 const field='<rect width="680" height="320" fill="#234e45"/>';
 const cover='<svg xmlns="http://www.w3.org/2000/svg" width="960" height="452" viewBox="0 0 680 320"><title>Tidal Rim: rising tide, formed paper</title>'+field+Art.terrain(1)+Art.sculpture(Rim.scenes[0],32,32)+'<g fill="#e8ead5" font-family="monospace" font-size="11"><text x="18" y="26">TIDAL RIM / FLOOD</text><text x="18" y="302">AZ 32 DEG  /  EL 32 DEG</text></g></svg>\n';
 files['images/rising-study.svg']=cover;
 for(const s of Rim.scenes){
 let str='<svg xmlns="http://www.w3.org/2000/svg" width="800" height="420" viewBox="0 0 800 420"><title>'+s.latin+' — target silhouettes and finite distance measurements</title><rect width="800" height="420" fill="#f4f1e5"/><g fill="#213c34" font-family="Arial,sans-serif"><text x="24" y="34" font-size="22">Tidal Rim / '+s.latin+'</text><text x="24" y="60" font-size="13">650 mm sight distance | Dashed rim: target | Solid rim: finite camera</text>';
 for(const [i,side] of ['A','B'].entries()){
 const ax=24+i*384,cx=ax+175;
 const raw=Rim.mesh(s).ring.map(p=>{const q=Rim.project(p,side==='A'?0:180,32,650);return [q.x,-q.y];});
 str+='<text x="'+ax+'" y="93" font-size="18">'+(i?'B / LEAF BOAT':'A / TIDE POOL')+'</text><g transform="translate('+cx+' 147) scale(3.8)"><path d="'+Art.silhouette(s,side)+'" fill="'+s.color+'" fill-opacity=".55" stroke="#984c36" stroke-width=".8" stroke-dasharray="1.3 1"/><path d="'+Art.path(raw,true)+'" stroke="#203e35" fill="none" stroke-width=".3"/></g>';
 const X=d=>ax+29+(d+12)*12.6,Y=e=>353-e*14;
 str+='<path d="M'+X(-12)+' 224V353H'+X(12)+'" stroke="#839083" fill="none"/><path d="M'+X(-12)+' '+Y(2)+'H'+X(12)+'" stroke="#65786a" stroke-dasharray="4 4"/>';
 for(const [axis,color] of [['azimuth','#91492d'],['elevation','#315f58']]){
 const line=Rim.scan(s,side,axis).map(p=>[X(p.angle),Y(p.error)]);
 str+='<path d="'+Art.path(line)+'" stroke="'+color+'" fill="none" stroke-width="2"/>';
 }
 str+='<g font-family="monospace" font-size="12"><text x="'+ax+'" y="'+(Y(2)+4)+'">2mm</text><text x="'+X(-12)+'" y="371">-12°</text><text x="'+(X(0)-5)+'" y="371">0°</text><text x="'+(X(12)-25)+'" y="371">+12°</text></g>';
 }
 str+='<text x="24" y="401" font-size="13" fill="#91492d">Azimuth offset</text><text x="150" y="401" font-size="13" fill="#315f58">Elevation offset</text><text x="385" y="401" font-size="13">Maximum corresponding-point error in mm</text></g></svg>\n';
 files['images/'+s.id+'-survey.svg']=str;
 }
 return files;
};
