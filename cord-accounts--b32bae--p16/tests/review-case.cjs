const {sample, solve, encode} = require("../core.js");
const record=sample("whole");
record.cords.P1s1[2]={kind:"other",raw:"双轴状，数值不明"};
record.cords.T1=encode(131);
const answer=solve(record);
console.log(JSON.stringify({observations:{P1:101,P2:29,T1:131,P1s1:record.cords.P1s1[2]},
  status:answer.status,count:answer.count??null,conflict:answer.conflict??[],unresolved:answer.unresolved},null,2));
require("node:assert/strict").equal(answer.status,"conflict");
