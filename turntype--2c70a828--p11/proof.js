'use strict';
const TurnProof = (() => {
  const model=typeof module==='undefined'?TurnModel:require('./model.js');
  function reading(guess,n) {
    if(typeof guess!=='string')throw Error('校样记录缺少试读。');
    const text=guess.trim();
    if(!/^[A-Za-z?]+$/.test(text)||text.length!==n)
      throw Error('每行填 '+n+' 个 A–Z 字母或问号（?）。');
    return text.toUpperCase();
  }
  function make(project,first,second) {
    const copy=model.read(project),n=copy.front.length;
    return {format:'turntype-proof',version:1,project:copy,
      readings:{front:reading(first,n),back:reading(second,n)}};
  }
  function read(raw){
    if(raw?.format!=='turntype-proof'||raw.version!==1||!raw.readings)throw Error('校样记录格式无效。');
    return make(raw.project,raw.readings.front,raw.readings.back);
  }
  function inspect(record,side) {
    const word=record.project[side];
    return [...word].map((target,i)=>({
      target,read:record.readings[side][i],slot:i,
      frontSlot:side==='front'?i:word.length-1-i,
      match:target===record.readings[side][i]
    }));
  }
  return {make,read,inspect};
})();
if(typeof module!=='undefined')module.exports=TurnProof;
