"use strict";
function makePlates(doc){
  const ns="http://www.w3.org/2000/svg", fragment=document.createDocumentFragment();
  function shape(root,tag,attrs,value){
    const el=document.createElementNS(ns,tag);
    for(const [k,v] of Object.entries(attrs))el.setAttribute(k,String(v));
    if(value!==undefined)el.textContent=value;
    root.append(el);return el;
  }
  for(let page=0;page<3;page++){
    const svg=shape(fragment,"svg",{viewBox:"0 0 210 297",xmlns:ns});
    const label=(x,y,value,size=4,extra={})=>shape(svg,"text",{x,y,"font-size":size,"font-family":"Noto Sans CJK SC, sans-serif",...extra},value);
    const line=(x1,y1,x2,y2)=>shape(svg,"line",{x1,y1,x2,y2,stroke:"#111","stroke-width":.35});
    label(15,17,["同页异供 ／ 母文","同页异供 ／ 甲遮片","同页异供 ／ 乙遮片"][page],5);
    label(15,29,doc.title,Math.min(7,175/([...doc.title].length+1)),{"font-weight":700});
    label(15,41,page ? "沿实线矩形开窗。将本页放在母文上，四角十字对齐。" : "母文留整。分别覆盖甲、乙遮片朗读，再叠上两张遮片。",3.6);
    label(15,49,page ? "立场 ／ "+doc.roles[page-1] : "从左至右按行读。空白格保留原位。",3.6);
    for(const [x,y] of [[12,62],[198,62],[12,222],[198,222]]){
      line(x-3,y,x+3,y);line(x,y-3,x,y+3);
    }
    for(const cell of Folio.positions(doc)){
      const x=15+30*cell.col, y=67+15*cell.row;
      if(!page){
        label(x+15,y+9,cell.word,Math.min(5.2,21/Math.max(1,[...cell.word].length)),
              {"text-anchor":"middle","dominant-baseline":"central"});
        label(x+1,y+2,String(cell.id+1),2.3);
      }else if(doc.marks[page-1].includes(cell.id)){
        shape(svg,"rect",{x:x+3,y:y+4.5,width:24,height:9,fill:"none",stroke:"#111","stroke-width":.3});
        label(x+1,y+2,String(cell.id+1),2.3);
      }
    }
    line(15,252,65,252);line(15,250,15,254);line(65,250,65,254);
    label(15,262,"50 mm 校准尺 · A4 单面 · 实际大小 100%",3.4);
    label(15,277,"每窗 24 × 9 mm　／　相邻纸桥至少 6 mm",3.2);
  }
  return fragment;
}
