"use strict";
const Weave = (() => {
  const size = 12;
  const motif = [
    "000000000000","000001000000","000011010000","000111011000",
    "001111011100","011111011110","000001000000","111111111110",
    "011111111100","000000000000","011001100110","100110011001",
  ];
  function example() {
    return {format:"foldback/1", title:"潮汐归舟", colors:["#e6cba5","#24465e"],
      front:motif.slice(), wishes:Array(size).fill(".".repeat(size))};
  }
  function read(doc) {
    if (!doc || doc.format!=="foldback/1" || typeof doc.title!=="string" || !doc.title.trim() ||
      doc.title.length>48 || doc.title.match(/[\u0000-\u001f\u007f]/)) throw Error("名称应为 1–48 个可见字符，文件格式须为 foldback/1。");
    if (!Array.isArray(doc.colors) || doc.colors.length!==2 ||
      !doc.colors.every(c=>typeof c==="string" && /^#[0-9a-f]{6}$/i.test(c)) ||
      doc.colors[0].toLowerCase()===doc.colors[1].toLowerCase()) throw Error("需要两种不同的六位纱色。");
    const check=(field,re)=>Array.isArray(doc[field]) && doc[field].length===size &&
      doc[field].every(s=>typeof s==="string" && s.length===size && re.test(s));
    if (!check("front",/^[01]+$/) || !check("wishes",/^[01.]+$/)) throw Error("图案与背面期望都需恰好 12 行、每行 12 格。");
    return {format:doc.format,title:doc.title.trim(),colors:doc.colors.slice(),front:doc.front.slice(),wishes:doc.wishes.slice()};
  }
  function backOf(rows) {
    return rows.map(row=>Array.from(row).reverse().map(c=>1-Number(c)).join(""));
  }
  function setCell(rows,y,x,s) { rows[y]=rows[y].slice(0,x)+s+rows[y].slice(x+1); }
  function conflicts(doc) {
    const back=backOf(doc.front), result=[];
    doc.wishes.forEach((row,y)=>Array.from(row).forEach((v,x)=>{
      if(v!=="." && v!==back[y][x]) result.push({x:x+1,row:size-y,expected:v,actual:back[y][x]});
    }));
    return result;
  }
  function draft(doc) {
    const picks=[];
    for(let row=1;row<=size;row++) for(let step=0;step<4;step++) {
      const shuttle=step%2, phase=Math.floor(step/2);
      const bits=Array.from({length:4*size},(_,end)=>{
        const yarn=end%2;
        if(yarn===shuttle) return Number(Math.floor(end/2)%2===phase);
        const upper=Number(doc.front[size-row][Math.floor(end/4)]);
        return Number(yarn===upper);
      });
      picks.push({pick:picks.length+1,row,shuttle,dir:phase?"R>L":"L>R",bits});
    }
    const keys=new Map(),threading=picks[0].bits.map((_,e)=>{
      const key=picks.map(p=>p.bits[e]).join("");
      if(!keys.has(key)) keys.set(key,keys.size+1);
      return keys.get(key);
    });
    for(const p of picks) {
      p.ends=p.bits.flatMap((bit,i)=>bit?[i+1]:[]);
      p.shafts=Array.from(new Set(p.ends.map(i=>threading[i-1]))).sort((a,b)=>a-b);
    }
    return {picks,threading,shafts:keys.size};
  }
  function csv(doc) {
    const d=draft(doc), header=["pick","design_row_bottom_1","shuttle","direction","color_hex","lift_ends_from_left","lift_shafts",...d.threading.map((_,i)=>`end_${i+1}`)];
    return [header.join(","),...d.picks.map(p=>[p.pick,p.row,"AB"[p.shuttle],p.dir,doc.colors[p.shuttle],p.ends.join(" "),p.shafts.join(" "),...p.bits].join(","))].join("\r\n")+"\r\n";
  }
  function shaftsCSV(doc) {
    const d=draft(doc);
    return ["end_from_left,yarn,color_hex,shaft",...d.threading.map((s,i)=>[i+1,"AB"[i%2],doc.colors[i%2],s].join(","))].join("\r\n")+"\r\n";
  }
  return {size,example,read,backOf,setCell,conflicts,draft,csv,shaftsCSV};
})();
if(typeof module!=="undefined") module.exports=Weave;
