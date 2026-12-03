const packetNames=['Tissue cutting master','Glue guide A','Glue guide B','Press covers & spine strips','Stack & calibration sheet'];
function escapeXML(v){return String(v).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&apos;'}[c]))}
function nameLines(name,line) {
  const context=document.createElement('canvas').getContext('2d');
  context.font='4px Arial, sans-serif';
  if(context.measureText(name).width<=174)return line(15,34,name,4);
  const chars=Array.from(new Intl.Segmenter(undefined,{granularity:'grapheme'}).segment(name),s=>s.segment);
  const middle=Math.ceil(chars.length/2);
  return [chars.slice(0,middle).join(''),chars.slice(middle).join('')].map((part,i)=>{
    const size=Math.min(4,4*174/Math.max(1,context.measureText(part).width));
    return line(15,32+5*i,part,size);
  }).join('');
}
const line=(x,y,s,size=3.3)=>'<text x="'+x+'" y="'+y+'" font-size="'+size+'">'+escapeXML(s)+'</text>';
const pageFooter=(i)=>'<path d="M 15 279 v-3 m0 1.5 h10 m0 -1.5 v3" stroke="black" stroke-width=".25" fill="none"/>'+line(29,279,'10 mm  ·  Verify after printing')+line(15,286,'A4   /   Print at 100%   /   Disable fit-to-page')+line(180,286,(i+1)+' / '+packetNames.length);
function pageFrame(d,page,body){
  const title=packetNames[page];
  return '<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297" role="img"><title>'+escapeXML(title)+'</title><g font-family="Arial, sans-serif" fill="#2b2927">'+line(15,14,'PLICA STUDIO   /   PATTERN PACKET',3)+line(15,26,title,7)+nameLines(d.name,line)+line(15,43,d.height+' mm high  ·  '+d.layers+' leaves  ·  '+d.pitch+' mm row pitch  ·  '+d.palette)+body+pageFooter(page)+'</g></svg>';
}
function assemblySheet(d){
  const joins=Plica.bonds(d);
  const perColumn=Math.ceil(joins.length/2);
  const boxes=joins.map((join,i)=>{
    const x=i<perColumn?15:111, y=74+(i%perColumn)*4.85;
    const note=join.to===1?'  /  close ring':'';
    return '<rect x="'+x+'" y="'+(y-2.5)+'" width="2.7" height="2.7" fill="none" stroke="#5a554c" stroke-width=".2"/>'+line(x+5,y,join.from+' to '+join.to+'    /    '+join.phase+'    /    page '+(join.phase==='A'?2:3)+note,2.85);
  }).join('');
  const half=d.layers/2;
  const text=line(15,51,'Cut '+half+' leaves in color 1 (odd) and '+half+' in color 2 (even), plus 2 covers and 2 spine strips.')+
    line(15,57,'Tick one box per join. Finish the spine and let the stack dry before the last B join.')+
    line(15,66,'JOIN     /     GUIDE     /     TEMPLATE',3)+line(111,66,'JOIN     /     GUIDE     /     TEMPLATE',3);
  const gauge='<rect x="144" y="215" width="50" height="50" fill="none" stroke="black" stroke-width=".22"/>'+
    line(15,221,'Check the print scale',5)+line(15,230,'Measure the square between line centers.')+
    line(15,236,'Width and height should each read 50 mm.')+
    line(15,245,'Enter both readings in Assembly to see the effect')+
    line(15,250,'on the printed pattern. Use actual-size printing')+
    line(15,255,'and check again before cutting.')+line(157,241,'50 × 50 mm',3.3);
  return pageFrame(d,4,text+boxes+gauge);
}
function sheetSVG(d,page){
  if(page===4)return assemblySheet(d);
  const profile='M 0 0 '+d.profile.map(p=>'L '+p[1]+' '+(p[0]*d.height)).join(' ')+' L 0 '+d.height+' Z';
  const title=packetNames[page],phase=page===1?'A':'B',rows=Plica.rows(d),color=Plica.palettes[d.palette];

  const cut='<path d="'+profile+'" fill="none" stroke="black" stroke-width=".25"/>';
  const instructions=[
    ['Cut '+d.layers+' identical tissue leaves. Stack with straight spines aligned.', 'Alternate '+d.palette+' paper colors, starting with color 1.'],
    ['Align the cut leaf on this stencil. Apply fine glue within the solid bands.', 'Use A between leaves 1–2, 3–4, continuing through '+(d.layers-1)+'–'+d.layers+'.'],
    ['Align the cut leaf on this stencil. Apply fine glue within the solid bands.', 'Use B between 2–3, 4–5, etc. Close the ring with B between '+d.layers+' and 1.'],
    ['Cut two identical card covers for pressing. Remove before opening the ring.', 'Cut two straight strips. Bond to the first and last leaf inside the 2 mm spine margin.']
  ][page];
  const glue=page===1||page===2?rows.filter(r=>r.phase===phase).map(r=>'<rect x="'+r.x1+'" y="'+(r.y-.4)+'" width="'+(r.x2-r.x1)+'" height=".8" fill="#765348"/>').join(''):'';
  return pageFrame(d,page,line(15,49,instructions[0])+line(15,54,instructions[1])+(page===3?line(15,59,'Bind the spine edges. Secure the loop tails beneath the strips and let the assembly dry.'):'')+'<g transform="translate(34 66)">'+cut+glue+'</g>'+line(17,66,'TOP',2.7)+line(17,66+d.height,'BASE',2.7)+(page===3?'<g fill="none" stroke="black" stroke-width=".25"><rect x="140" y="66" width="2" height="'+d.height+'"/><rect x="150" y="66" width="2" height="'+d.height+'"/></g>'+line(135,63,'SPINE STRIPS',2.6):'')+(page===0?'<rect x="151" y="65" width="8" height="5" fill="'+color[0]+'"/><rect x="151" y="73" width="8" height="5" fill="'+color[1]+'"/>'+line(162,69,'1 / odd')+line(162,77,'2 / even'):''));
}
