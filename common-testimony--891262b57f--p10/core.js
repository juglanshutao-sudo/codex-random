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
  function positions(doc){
    const cells=[]; let row=0;
    for(const line of doc.lines){
      line.forEach((word,i)=>cells.push({id:cells.length, word, row:row+Math.floor(i/6), col:i%6}));
      row+=Math.ceil(line.length/6);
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
  return {sample,validate,positions,subsets,reading,transcript,clone};
})();
if (typeof module !== "undefined") module.exports=Folio;
