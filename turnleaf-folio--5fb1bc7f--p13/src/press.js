(function (root, factory) {
  const api = factory(typeof module === "object" && module.exports ? require("./folio.js") : root.Folio);
  if (typeof module === "object" && module.exports) module.exports = api;
  else root.Press = api;
})(globalThis, function (F) {
  "use strict";
  const esc = s => String(s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
  const serif = "Georgia, 'Noto Serif CJK SC', 'Songti SC', SimSun, serif";
  const sans = "Arial, 'Noto Sans CJK SC', 'Microsoft YaHei', sans-serif";
  const ink = "#233e35", red = "#af482f", moss = "#406858", paper = "#f9f4e7";
  const tones = {C:ink,L:red,R:moss};
  const wingName = {L:"左翼", R:"右翼", C:"底页"};
  const steps = arr => arr.length ? arr.map(w=>wingName[w]).join(" → ") : "完全展开";
  function txt(x,y,s,size,extra="") {
    return '<text x="'+x+'" y="'+y+'" font-size="'+size+'" '+extra+'>'+esc(s)+'</text>';
  }
  function rect(x,y,w,h,style="",attrs="") {
    return '<rect x="'+x+'" y="'+y+'" width="'+w+'" height="'+h+'" '+style+' '+attrs+'/>';
  }
  function line(x1,y1,x2,y2,style) {
    return '<line x1="'+x1+'" y1="'+y1+'" x2="'+x2+'" y2="'+y2+'" '+style+'/>';
  }
  function boundedSolution(p) {
    const s=F.solve(p);
    if(s.conflicts.length) throw Error("字面冲突尚未解决，印样与读本暂无法生成");
    return s;
  }
  function geometry(p) {
    return {pageWidth:297,pageHeight:210,panel:88,cell:88/p.cols,row:21,left:16.5,top:(210-21*p.rows)/2};
  }
  function sheet(p,side) {
    if (!["front","back"].includes(side)) throw Error("未知版面");
    const result=boundedSolution(p), g=geometry(p), back=side==="back";
    const X=x=>back?297-x:x;
    const parts=['<svg xmlns="http://www.w3.org/2000/svg" width="297mm" height="210mm" viewBox="0 0 297 210" role="img" aria-labelledby="sheet-title" font-family="'+sans+'" fill="'+ink+'"><title id="sheet-title">'+esc(p.title)+(back?' · 背版':' · 正版')+'</title>'];
    parts.push(txt(16.5,16,"TURNLEAF   /   FOLIO",3.6,'font-weight="bold" letter-spacing=".45"'),txt(280.5,16,back?"02   /   VERSO":"01   /   RECTO",3.6,'text-anchor="end" letter-spacing=".4"'));
    parts.push(line(16.5,20,280.5,20,'stroke="'+ink+'" stroke-width=".4"'),txt(16.5,34,p.title,8,'font-family="'+serif+'"'),txt(16.5,41,p.author,3.0),txt(280.5,32,back?"背版  ·  双面短边翻页":"正版  ·  从此面裁切",4.1,'text-anchor="end"'));
    for(const [i,wing] of ["L","C","R"].entries()){
      const start=g.left+i*g.panel, label=wingName[wing]+"   /   "+wing;
      parts.push(txt(X(start+44),g.top-4,label,3.4,'text-anchor="middle"'));
      for(let r=1;r<=p.rows;r++) for(let c=1;c<=p.cols;c++){
        const cx=X(start+(c-.5)*g.cell),cy=g.top+(r-.5)*g.row;
        const id=wing+"-"+(back?"B":"F")+"-"+r+"."+c;
        const hole=wing!=="C" && p.windows[wing].some(pos=>pos[0]===r && pos[1]===c);
        parts.push(rect(cx-g.cell/2,cy-g.row/2,g.cell,g.row,'fill="none" stroke="#b8b9a9" stroke-width=".17"'));
        if(hole){
          parts.push(rect(cx-g.cell/2+2.8,cy-7.25,g.cell-5.6,14.5,'fill="none" stroke="'+(back?"#a5a894":red)+'" stroke-width="'+(back?".16":".38")+'"','class="window"'));
          if(!back) parts.push(txt(cx,cy+1,"切窗",2.9,'text-anchor="middle" fill="'+red+'"'));
        } else if(result.ink[id]) {
          const word=result.ink[id], size=Math.min(6,(g.cell-8)/[...word].length);
          parts.push(txt(cx,cy+size*.32,word,size,'class="letter" text-anchor="middle" font-family="'+serif+'" fill="'+tones[wing]+'"'));
        } else {
          parts.push(line(cx-1.6,cy,cx+1.6,cy,'stroke="#c2c4b2" stroke-width=".28"'));
        }
        parts.push(txt(cx-g.cell/2+1,cy-g.row/2+2.1,id,1.75,'fill="#555f52"'));
      }
    }
    parts.push(rect(g.left,g.top,3*g.panel,g.row*p.rows,'fill="none" stroke="'+ink+'" stroke-width=".42"','class="trim"'));
    for(let i=1;i<=2;i++){
      const x=X(g.left+i*g.panel);
      parts.push(line(x,g.top,x,g.top+p.rows*g.row,'class="hinge" stroke="'+ink+'" stroke-width=".48" stroke-dasharray="2 1.35"'));
    }
    for(const [x,y,num] of [[11,42,1],[286,42,2],[11,168,3],[286,168,4]]){
      const cx=X(x);
      parts.push(line(cx-2,y,cx+2,y,'stroke="'+ink+'" stroke-width=".25"'),line(cx,y-2,cx,y+2,'stroke="'+ink+'" stroke-width=".25"'));
      for(let k=0;k<num;k++) parts.push('<circle cx="'+X(x-1.5+k)+'" cy="'+(y+3.3)+'" r=".27"/>');
    }
    parts.push(txt(16.5,181,"装配",4.3,'font-family="'+serif+'"'),txt(35,181,"A4 横向 · 实际大小 100% · 双面短边翻页",3.15),txt(16.5,188,"对光检查四个带点十字。沿外框裁下，剪开全部红色内窗，压折两条虚线。",3.15),txt(16.5,195,"正面向上，从完全展开起，将指定纸翼依次向中央折。后折者在上，只读中央字格。",3.15));
    parts.push(line(230.5,188,280.5,188,'stroke="'+ink+'" stroke-width=".4"'),line(230.5,186,230.5,190,'stroke="'+ink+'" stroke-width=".4"'),line(280.5,186,280.5,190,'stroke="'+ink+'" stroke-width=".4"'),txt(255.5,195,"50 mm",3.25,'text-anchor="middle"'));
    return parts.join("")+"</svg>";
  }
  function reading(p,index,interactive=false) {
    const result=F.solve(p), state=p.states[index], grid=result.projections[index], width=460,height=320;
    const left=33,top=65,w=394/p.cols,h=197/p.rows;
    const parts=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 460 320" role="'+(interactive?"group":"img")+'" aria-label="'+esc(p.title+" · "+state.name)+'" fill="'+ink+'" font-family="'+sans+'">',rect(0,0,width,height,'fill="'+paper+'"')];
    parts.push(txt(26,30,p.title+"   /   FOLIO",10,'letter-spacing="1" fill="#506457"'),txt(433,30,('0'+(index+1)).slice(-2)+'  /  '+String(p.states.length).padStart(2,"0"),12,'text-anchor="end" fill="'+red+'"'),line(26,45,434,45,'stroke="'+ink+'" stroke-width=".9"'));
    grid.forEach((row,r)=>row.forEach((pane,c)=>{
      const x=left+c*w,y=top+r*h, word=result.ink[pane.id], size=Math.min(31,(w-10)/Math.max(1,[...(word||"×")].length),h*.53);
      const props=interactive?' tabindex="0" role="button" data-r="'+r+'" data-c="'+c+'" aria-label="'+esc((r+1)+"行"+(c+1)+"列 "+(word||"冲突")+" "+pane.id)+'"':"";
      parts.push('<g'+props+'>'+rect(x,y,w,h,'fill="transparent" class="hit"')+txt(x+w/2,y+h*.52+size*.28,word||"×",size,'text-anchor="middle" fill="'+(word?tones[pane.wing]:red)+'" font-family="'+serif+'"')+txt(x+w/2,y+h*.86,pane.id,Math.min(8,h*.18),'text-anchor="middle" letter-spacing="1" fill="#576b5e"')+'</g>');
      if(r===0 && c>0) parts.push(line(x,top+4,x,top+197-3,'stroke="#c4c7b4" stroke-width=".7" stroke-dasharray="2 4"'));
    }));
    parts.push(line(26,275,434,275,'stroke="'+ink+'" stroke-width=".9"'),txt(27,300,state.name,14,'font-family="'+serif+'"'),txt(432,300,steps(state.folds),11,'text-anchor="end" fill="#526659"'));
    return parts.join("")+"</svg>";
  }
  function htmlDocument(p,mode) {
    boundedSolution(p);
    const plates=mode==="print"?[sheet(p,"front"),sheet(p,"back")]:p.states.map((s,i)=>reading(p,i));
    const css=mode==="print"?"@page{size:297mm 210mm;margin:0}section{width:297mm;height:210mm}":"@page{size:A5 landscape;margin:8mm}section{width:183mm;max-width:100%;margin:0 auto 10px}svg{display:block;width:100%}";
    return '<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>'+esc(p.title)+(mode==="print"?" · 双面印样":" · 折态读本")+'</title><style>*{box-sizing:border-box}html,body{margin:0}section{break-after:page}section:last-child{break-after:auto}svg{display:block}'+css+'@media screen{body{background:#757e71}section{background:white;margin:12px auto;max-width:100%;height:auto}svg{width:100%;height:auto}}@media print{*{print-color-adjust:exact;-webkit-print-color-adjust:exact}section{margin-bottom:0}}</style>'+plates.map(s=>"<section>"+s+"</section>").join("")+"</html>";
  }
  return {esc,steps,wingName,geometry,sheet,reading,htmlDocument};
});
