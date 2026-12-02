/* All coordinates, including independent signed knife offsets, are in millimetres. */
"use strict";
const Proof = (() => {
  const ink = ["#77979b","#b9b179","#c78d6d","#6a8282","#c3b08c","#8c868e"];
  const motifs = ["Beacon","Cypress","Sailboat","Cottage","Windmill","Reeds","None"];
  function card(name, layers, motif=6, i=0) {
    const lines = {};
    for (const [j, layer] of layers.entries()) {
      lines[layer.key] = {left:layer.base,right:layer.base,ls:0,rs:0,mid:motif===6 ? layer.base : layer.base + Math.sin(i*1.8+j)*4};
    }
    return {name,motif,lines,scan:""};
  }
  function sample() {
    const layers = [{key:"ridge",label:"远山",base:24,color:"#92aa9b"},{key:"shore",label:"河岸",base:37,color:"#bdcba6"},{key:"bank",label:"近岸",base:56,color:"#466d64"}];
    const cards=["灯塔","柏树林","渡船","岸屋","风车","芦苇"].map((n,i)=>card(n,layers,i,i));
    cards[2].lines.shore.right+=2.4;
    return {format:"myriorama/1",title:"河口六景",width:50,height:72,cut:0.5,tolerance:0.6,angle:16,layers,cards};
  }
  function check(d) {
    const num=(v,lo,hi)=>typeof v==="number" && Number.isFinite(v) && v>=lo && v<=hi;
    const label=v=>typeof v==="string" && v.trim().length>0 && v.length<=90;
    if(!d || d.format!=="myriorama/1" || !label(d.title))throw Error("工程格式或标题无效");
    if(!num(d.width,30,95)||!num(d.height,35,115)||!num(d.cut,0,2)||!num(d.tolerance,0,10)||!num(d.angle,0,180))throw Error("尺寸或校样参数超出范围");
    if(!Array.isArray(d.layers)||d.layers.length<1||d.layers.length>8||!Array.isArray(d.cards)||d.cards.length<1||d.cards.length>48)throw Error("支持 1–48 张牌、1–8 条轮廓");
    const keys=new Set();
    for(const l of d.layers){
      if(!l || typeof l.key!=="string" || !/^[A-Za-z][\w-]{0,39}$/.test(l.key)||["constructor","prototype","toString"].includes(l.key)||keys.has(l.key)||!label(l.label)||!num(l.base,0,d.height)||!/^#[\da-f]{6}$/i.test(l.color))throw Error("轮廓编号、颜色或高度无效");
      keys.add(l.key);
    }
    for(const c of d.cards){
      if(!c||!label(c.name)||!Number.isInteger(c.motif)||c.motif<0||c.motif>=motifs.length||!c.lines||typeof c.lines!=="object"||Array.isArray(c.lines))throw Error("卡面资料无效");
      if(c.scan!=="" && (typeof c.scan!=="string" || !/^data:image\/(?:png|jpeg);base64,[A-Za-z0-9+/]+=*$/.test(c.scan)))throw Error("扫描图须为嵌入的 PNG 或 JPEG");
      for(const [k,v] of Object.entries(c.lines)){
        if(!keys.has(k)||!v||!["left","right","mid"].every(a=>num(v[a],0,d.height))||!["ls","rs"].every(a=>num(v[a],-3,3)))throw Error("卡面轮廓坐标无效");
      }
    }
    return d;
  }
  function loadSaved(d) {
    let restored=0;
    // V1's unillustrated cards inherited a demo-only height displacement.
    // Recover only its exact signature; normal validation handles other errors.
    if(d?.format==="myriorama/1" && Array.isArray(d.cards) && Array.isArray(d.layers)){
      for(const c of d.cards){
        if(c?.motif!==6)continue;
        d.layers.forEach((layer,j)=>{
          const v=c.lines?.[layer?.key];
          if(v && (v.mid<0 || v.mid>d.height) && v.left===layer.base && v.right===layer.base &&
             v.ls===0 && v.rs===0 && Math.abs(v.mid-layer.base-4*Math.sin(j))<1e-10){
            v.mid=layer.base;restored++;
          }
        });
      }
    }
    return {deck:check(d),restored};
  }
  function compare(d,ai,bi) {
    const rows=d.layers.map(l=>{
      const a=d.cards[ai].lines[l.key], b=d.cards[bi].lines[l.key];
      if(!a||!b)return {key:l.key,missing:true,bad:true};
      const nominal=Math.abs(a.right-b.left);
      const angle=Math.abs(Math.atan(a.rs)-Math.atan(b.ls))*180/Math.PI;
      let gap=-1, da=0, db=0;
      for(const x of [-d.cut,d.cut]) for(const y of [-d.cut,d.cut]){
        const distance=Math.abs(a.right+a.rs*x-b.left-b.ls*y);
        if(distance>gap){gap=distance;da=x;db=y;}
      }
      return {key:l.key,nominal,gap,angle,da,db,bad:gap>d.tolerance+1e-9||angle>d.angle+1e-9};
    });
    return {ai,bi,rows,bad:rows.some(r=>r.bad)};
  }
  function report(d){
    const pairs=[];
    for(let a=0;a<d.cards.length;a++)for(let b=0;b<d.cards.length;b++)if(a!==b)pairs.push(compare(d,a,b));
    return pairs;
  }
  function compareEdit(before,after){
    const first=report(before),second=report(after);
    const changes=[];
    for(let i=0;i<first.length;i++){
      const oldPair=first[i],newPair=second[i];
      for(let j=0;j<oldPair.rows.length;j++){
        const prior=oldPair.rows[j],current=newPair.rows[j];
        const changed=["missing","bad","gap","angle","nominal","da","db"].some(k=>prior[k]!==current[k]);
        if(changed)changes.push({
          ai:oldPair.ai,bi:oldPair.bi,left:after.cards[oldPair.ai].name,right:after.cards[oldPair.bi].name,
          layer:after.layers[j].label,prior,current
        });
      }
    }
    // A change record represents a specific applied edit, even if later shuffled.
    const limits=d=>({cut:d.cut,tolerance:d.tolerance,angle:d.angle});
    return {format:"myriorama/change-1",title:after.title,pairs:first.length,
      before_failed:first.filter(p=>p.bad).length,after_failed:second.filter(p=>p.bad).length,
      before_limits:limits(before),after_limits:limits(after),changes};
  }
  function severity(row,d){
    if(row.missing)return Infinity;
    const ratio=(n,t)=>t===0?(n>1e-9?Infinity:0):n/t;
    return Math.max(ratio(row.gap,d.tolerance),ratio(row.angle,d.angle));
  }
  function path(v,w){
    const e=2.5, q=w/2, a=v.left+v.ls*e, b=v.right-v.rs*e, h=(q-e)/3;
    return `M -3 ${v.left-3*v.ls} L ${e} ${a} C ${e+h} ${a+h*v.ls} ${q-h} ${v.mid} ${q} ${v.mid} S ${w-e-h} ${b-h*v.rs} ${w-e} ${b} L ${w+3} ${v.right+3*v.rs}`;
  }
  return {sample,check,loadSaved,compare,compareEdit,report,severity,path,card,ink,motifs};
})();
if(typeof module!=="undefined")module.exports=Proof;
