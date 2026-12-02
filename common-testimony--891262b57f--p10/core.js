/* Common Testimony. State is portable JSON; word indices are zero based. */
"use strict";
const Folio = (() => {
  const sample = {
    format: "common-testimony/1",
    title: "码头的末班船",
    roles: ["道歉的人", "辩解的人"],
    lines: [
      ["收班以后，","我把","最后","一盏灯","留在","码头。"],
      ["有人","问我，","是风","先来，","还是船","先走。"],
      ["我","承认，","那晚","我","看见了","你"],
      ["举起的","手。","其实","我","本想","等你，"],
      ["铃","却","响了。","我","没有","等你。"]
    ],
    marks: [[12,13,14,15,16,17,18,19,27,28,29],[14,15,16,17,18,19,20,21,22,23,24,25,26]]
  };
  const clone = value => JSON.parse(JSON.stringify(value));
  function validate(raw) {
    function need(ok, msg){ if (!ok) throw Error(msg); }
    function label(s,max){return typeof s === "string" && s.trim().length > 0 &&
      [...s].length <= max && !/[\u0000-\u001f\u007f]/u.test(s);}
    need(raw && raw.format === sample.format,"作品格式不匹配。");
    need(label(raw.title,36),"标题需为 1–36 个字符。");
    need(Array.isArray(raw.roles) && raw.roles.length === 2 && raw.roles.every(x=>label(x,16)),"请填写两种立场，各至多 16 个字符。");
    need(Array.isArray(raw.lines) && raw.lines.length > 0 && raw.lines.length <= 10,"母文需为 1–10 行。");
    let rows = 0;
    for(const line of raw.lines){
      need(Array.isArray(line) && line.length && line.length<=60,"每行至少要有一个词格，母文至多 60 格。");
      need(line.every(w=>label(w,8) && !/\s/u.test(w)),"每格需为 1–8 个无空白字符。可用空格分词。");
      rows += Math.ceil(line.length / 6);
    }
    need(rows<=10,"印版最多十排，每排六格。请缩短母文或减少手动换行。");
    const count=raw.lines.flat().length;
    need(Array.isArray(raw.marks) && raw.marks.length === 2,"缺少两份选词。");
    for(const ids of raw.marks){
      need(Array.isArray(ids) && ids.length<=count && new Set(ids).size===ids.length &&
        ids.every(id=>Number.isInteger(id) && id>=0 && id<count),"选词位置重复或越界。");
    }
    return clone({format:sample.format, title:raw.title.trim(), roles:raw.roles.map(x=>x.trim()),
      lines:raw.lines,marks:raw.marks.map(ids=>ids.slice().sort((a,b)=>a-b))});
  }
  function positions(doc,columns=6){
    const cells=[]; let row=0;
    for(const line of doc.lines){
      line.forEach((word,i)=>cells.push({id:cells.length, word, row:row+Math.floor(i/columns), col:i%columns}));
      row+=Math.ceil(line.length/columns);
    }
    return cells;
  }
  function subsets(doc){
    const [a,b]=doc.marks;
    return [a,b,a.filter(id=>b.includes(id))];
  }
  function reading(doc,ids){
    const words=doc.lines.flat();
    return ids.map(i=>words[i]).join("");
  }
  function transcript(doc){
    const sets=subsets(doc);
    return [doc.title,"","母文",...doc.lines.map(line=>line.join("")),"",
      ...sets.flatMap((ids,i)=>[[...doc.roles,"共同底稿"][i],reading(doc,ids)||"〔空〕",
        "词位 "+(ids.map(n=>n+1).join("、")||"无"),""])].join("\n");
  }
  function blankCopy(doc){
    return validate({...doc,marks:[[],[]]});
  }
  const roleFormat="common-testimony/role/1";
  function roleFile(doc,side){
    if(side!==0&&side!==1)throw Error("请先打开自己的圈词页。");
    const {title,roles,lines,marks}=validate(doc);
    return {format:roleFormat,mother:{title,roles,lines},side,positions:marks[side]};
  }
  function mergeRole(doc,file,reader){
    if(!file||file.format!==roleFormat)throw Error("请选择单人稿 JSON。完整稿请用「重开作品」。");
    if(reader!==0&&reader!==1)throw Error("请先打开自己的圈词页。");
    const {side,mother,positions}=file;
    if(side!==0&&side!==1)throw Error("角色编号无效。");
    if(side===reader)throw Error("这是当前角色的稿件。请在另一角色的圈词页接收。");
    if(!mother||typeof mother!=="object")throw Error("单人稿缺少母文。");
    const marks=[[],[]];marks[side]=positions;
    const incoming=validate({format:sample.format,title:mother.title,roles:mother.roles,lines:mother.lines,marks});
    const current=validate(doc);
    // Compare the entire supplied identity. Identical visible text with new word
    // boundaries or new line breaks represents a different physical manuscript.
    if(JSON.stringify(incoming.lines)!==JSON.stringify(current.lines))
      throw Error("母文词格或分行不同。请重开共同的空白母文，再接收这份稿。");
    if(incoming.title!==current.title||JSON.stringify(incoming.roles)!==JSON.stringify(current.roles))
      throw Error("作品标题或角色立场不同。请核对共同母文的版本。");
    current.marks[side]=incoming.marks[side];
    return current;
  }
  return {sample,validate,positions,subsets,reading,transcript,clone,blankCopy,roleFile,mergeRole};
})();
if (typeof module !== "undefined") module.exports=Folio;
