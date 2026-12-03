"use strict";
const MeetData=(()=>{
  const courseLabels={SCM:"25 米短池",LCM:"50 米长池",SCY:"25 码短池"};
  const headers=["id","name","course","length","back_cs","breast_cs","fly_cs","free_cs","source"];
  const demo=`id,name,course,length,back_cs,breast_cs,fly_cs,free_cs,source
A01,程澈,SCM,50,2700,3000,,,冬训测验 · 单项计时
B02,沈舟,SCM,50,2800,4000,,,冬训测验 · 单项计时
C03,叶青,SCM,50,,,2600,,冬训测验 · 单项计时
D04,许岸,SCM,50,,,,2500,冬训测验 · 单项计时
E05,林溪,SCM,50,3200,3200,2750,2750,冬训测验 · 单项计时
F06,江禾,SCM,50,,,2900,2800,冬训测验 · 单项计时
E05,林溪,LCM,50,3000,3000,,,长池记录 · 单项计时`;
  function readRows(text) {
    text=text.replace(/^\uFEFF/,"");
    if (text.length>400000) throw Error("文件超过 400,000 字符。请仅保留本组报名记录。");
    const rows=[]; let row=[],cell="",quoted=false,closed=false,line=1,start=1;
    const pushCell=()=>{row.push(cell.trim());cell="";closed=false;};
    const pushRow=()=>{pushCell();if(row.some(x=>x!==""))rows.push({line:start,values:row});row=[];start=line+1;};
    for(let i=0;i<text.length;i++){
      const c=text[i];
      if(quoted) {
        if(c==='"' && text[i+1]==='"') {cell+='"';i++;}
        else if(c==='"'){quoted=false;closed=true;}
        else {cell+=c;if(c==="\n")line++;}
      } else if(c===",") pushCell();
      else if(c==="\n" || c==="\r"){if(c==="\r"&&text[i+1]==="\n")i++;pushRow();line++;}
      else if(c==='"' && !cell && !closed) quoted=true;
      else if(c==='"'||closed) throw Error(`第 ${line} 行引号位置不正确。`);
      else cell+=c;
    }
    if(quoted) throw Error(`第 ${start} 行引号未闭合。`);
    pushRow();return rows;
  }
  function parse(text,course,length) {
    if(!Object.hasOwn(courseLabels,course)||!["50","100"].includes(String(length))) throw Error("请选择有效的池制和棒长。");
    const rows=readRows(text);
    if (!rows.length || rows[0].values.join(",")!==headers.join(",")) throw Error("表头应为 "+headers.join(","));
    const people=new Map(); let excluded=0,matched=0;
    for (const {line,values:v} of rows.slice(1)) {
      const fail=message=>{throw Error(`第 ${line} 行：${message}`);};
      if(v.length!==headers.length) fail("需要 9 列；含逗号的字段请加双引号。");
      const [id,name,c,l,...rest]=v, source=rest[4], fields=rest.slice(0,4);
      if (!/^[A-Za-z0-9_-]{1,32}$/.test(id)||!name) fail("编号限 1–32 位英数、连字符及下划线，姓名必填。");
      if (!Object.hasOwn(courseLabels,c)||!/^\d+$/.test(l)||Number(l)<=0) fail("池制须为 SCM、LCM 或 SCY，距离须为正整数。");
      const times=fields.map(x=>{
        if(x==="")return null;
        if(!/^[1-9]\d{0,6}$/.test(x))fail("成绩须为正整数百分秒，最多 7 位；缺测留空。");
        return Number(x);
      });
      if(times.some(t=>t!==null)&&!source)fail("有成绩的记录需保留来源。");
      if(c!==course || +l!==+length) {excluded++;continue;}
      matched++;
      const p=people.get(id)||{id,name,times:Array(4).fill(null),sources:Array(4).fill("")};
      if(p.name!==name)fail("同一编号对应不同姓名。");
      times.forEach((t,i)=>{
        if(t===null)return;
        if(p.times[i]!==null)fail("同一编号、泳姿和场制有多条成绩，请先确认取用哪一条。");
        p.times[i]=t;p.sources[i]=source;
      });
      people.set(id,p);
    }
    if(people.size>40) throw Error("本工具用于一组至多 40 名队员，请拆分组别。");
    return {people:[...people.values()].sort((a,b)=>a.id<b.id?-1:1),excluded,matched};
  }
  function csv(rows) {
    return "\uFEFF"+rows.map(row=>row.map(value=>{
      let s=String(value??"");if(/^[=+@\-\t\r]/.test(s))s="'"+s;
      return '"'+s.replaceAll('"','""')+'"';
    }).join(",")).join("\r\n")+"\r\n";
  }
  return {demo,courseLabels,headers,parse,csv};
})();
if (typeof module!=="undefined")module.exports=MeetData;
