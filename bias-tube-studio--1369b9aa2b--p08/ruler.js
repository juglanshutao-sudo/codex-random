/* Standalone vector PDF writer. All drawing calls use millimetres from the top left. */
(function (root) {
  'use strict';
  const mm=72/25.4, paperWidth=297, paperHeight=210, travel=220, overlap=10;
  function dimensions(s,unit){
    const pitch=s.width*(unit==='in'?25.4:10)*Math.SQRT2;
    const length=s.rows*pitch;
    const pages=Math.max(1,Math.ceil((length-overlap-1e-8)/travel));
    if(pitch<8) throw Error('此定位尺支持针位间距至少 8 mm 的方案。较密针位可按表格量取。');
    if(pages>30) throw Error('此方案需要超过 30 张 A4 定位尺。请使用针位表逐点量取。');
    return {pitch,length,pages};
  }
  function pageContent(s,unit,layout,page){
    const f=x=>Number(x.toFixed(5)), px=x=>f(x*mm), py=y=>f((paperHeight-y)*mm);
    const x0=23,start=page*travel,end=Math.min(layout.length,start+travel+overlap);
    const pos=global=>x0+global-start;
    const cmds=[];
    function pen(r,g,b){cmds.push([r,g,b,'RG',r,g,b,'rg'].join(' '));}
    function line(x,y,u,v,weight=.24){
      cmds.push(px(weight)+' w '+px(x)+' '+py(y)+' m '+px(u)+' '+py(v)+' l S');
    }
    function text(x,y,sz,words,bold=false){
      const escaped=words.replace(/[\\()]/g,c=>'\\'+c);
      cmds.push('BT /'+(bold?'B':'F')+' '+sz+' Tf '+px(x)+' '+py(y)+' Td ('+escaped+') Tj ET');
    }
    function cross(x,y,size=1.8){
      line(x-size,y,x+size,y,.26);line(x,y-size,x,y+size,.26);
    }
    pen(.08,.20,.17);
    text(15,18,21,'Bias Tube Studio',true);text(15,26,10,'STITCH-LINE TRANSFER RULER  /  A4 LANDSCAPE');
    text(222,17,12,'TILE '+(page+1)+' / '+layout.pages,true);
    text(222,24,10,'Actual size  |  100%');
    line(15,32,282,32);
    text(15,41,11,'Square '+s.side+' '+unit+'    Strip '+s.width+' '+unit+'    Seam '+s.seam+' '+unit+'    Offset '+s.offset+'    /    '+s.rows+' full rows',true);
    text(15,49,10,'Place the first target (0) on the intersection of the upper bias edge and the marked stitch line. Align the track with that stitch line.');
    text(15,56,10,'Cut out each track on its dotted frame. Prick the targets or fold on the baseline. Pin the mate printed below each target; FREE stays open.');
    text(15,63,10,'Trim the outgoing track at TRIM. Slide the next tile underneath, align both registration crosses, then tape the 10 mm overlap.');
    for(const [track,y] of [['L',90],['R',130]]){
      pen(.32,.39,.35);
      cmds.push('[3 3] 0 d');
      for(const [x1,y1,x2,y2] of [[15,y-20,282,y-20],[282,y-20,282,y+12],[282,y+12,15,y+12],[15,y+12,15,y-20]])line(x1,y1,x2,y2,.18);
      cmds.push('[] 0 d');
      text(258,y-12,9,track==='L'?'LEFT':'RIGHT',true);
      text(258,y-6,8,'Tube seam');
      pen(.08,.20,.17);
      line(x0,y,pos(end),y,.30);
      // Each join has two registration crosses 10 mm apart, placed on every track.
      const registration=new Set();
      if(page>0){registration.add(start);registration.add(start+overlap);}
      if(page+1<layout.pages){registration.add(start+travel);registration.add(start+travel+overlap);}
      for(const g of registration){
        cross(pos(g),y-11);
      }
      if(page>0)text(pos(start),y-14,7,'JOIN '+start+' / '+(start+overlap)+' mm');
      if(page+1<layout.pages)text(pos(start+travel)-12,y-14,7,'JOIN '+(start+travel)+' / '+(start+travel+overlap)+' mm');
      if(page+1<layout.pages){
        const trimX=pos(start+travel+overlap);
        cmds.push('[2 2] 0 d');
        line(trimX,y-19,trimX,y+11,.18);
        cmds.push('[] 0 d');text(trimX+2,y+6,7,'TRIM');
      }
      for(let i=0;i<=s.rows;i++){
        const g=i*layout.pitch;
        if(g<start-1e-7 || g>end+1e-7)continue;
        const x=pos(g);
        pen(.08,.20,.17);
        line(x,y-4,x,y+2,.35);
        text(x-1,y-5,8,track+i,true);
        const mate=track==='R'?i+s.offset:i-s.offset;
        const paired=Math.abs(s.offset)<s.rows && mate>=0 && mate<=s.rows;
        pen(.55,.20,.09);
        text(x-1,y+7,7,paired?(track==='R'?'L':'R')+mate:'FREE');
      }
      if(page===0)text(x0+2,y-11,7,'0 = BIAS EDGE x STITCH LINE');
    }
    pen(.08,.20,.17);
    text(15,155,12,'Check print scale before transferring',true);
    line(23,173,73,173,.4);line(23,171,23,175,.4);line(73,171,73,175,.4);
    text(37,180,9,'50 mm');
    line(93,161,93,181,.4);line(91,161,95,161,.4);line(91,181,95,181,.4);
    text(98,173,9,'20 mm');
    text(135,164,10,'Print at 100% on A4 landscape. Disable fit-to-page.');
    text(135,172,10,'Measure both calibration bars with a physical ruler.');
    text(135,180,10,'If either length differs, correct print scale before use.');
    line(15,189,282,189);
    text(15,198,9,'Track interval on this tile: '+f(start)+' to '+f(end)+' mm');
    text(200,198,9,'Pin pitch: '+f(layout.pitch)+' mm');
    return cmds.join('\n')+'\n';
  }
  function make(s,unit){
    const layout=dimensions(s,unit);
    const objects=[null,'<< /Type /Catalog /Pages 2 0 R >>','',
      '<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>',
      '<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>'];
    const children=[];
    for(let i=0;i<layout.pages;i++){
      const id=objects.length;children.push(id+' 0 R');
      objects.push('<< /Type /Page /Parent 2 0 R /MediaBox [0 0 '+(paperWidth*mm).toFixed(5)+' '+(paperHeight*mm).toFixed(5)+'] /Resources << /Font << /F 3 0 R /B 4 0 R >> >> /Contents '+(id+1)+' 0 R >>');
      const stream=pageContent(s,unit,layout,i);
      objects.push('<< /Length '+stream.length+' >>\nstream\n'+stream+'endstream');
    }
    objects[2]='<< /Type /Pages /Count '+children.length+' /Kids ['+children.join(' ')+'] >>';
    let pdf='%PDF-1.4\n';const offsets=[0];
    for(let i=1;i<objects.length;i++){
      offsets.push(pdf.length);pdf+=i+' 0 obj\n'+objects[i]+'\nendobj\n';
    }
    const xref=pdf.length;
    pdf+='xref\n0 '+objects.length+'\n0000000000 65535 f \n'+offsets.slice(1).map(n=>String(n).padStart(10,'0')+' 00000 n \n').join('');
    return pdf+'trailer\n<< /Size '+objects.length+' /Root 1 0 R >>\nstartxref\n'+xref+'\n%%EOF\n';
  }
  const api={dimensions,make};
  if(typeof module!=='undefined' && module.exports)module.exports=api;
  root.biasRuler=api;
})(globalThis);
