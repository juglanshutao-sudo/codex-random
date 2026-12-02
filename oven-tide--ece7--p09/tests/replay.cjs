const fs=require("node:fs"),g=require("../oven.js");
const d=JSON.parse(fs.readFileSync(process.argv[2],"utf8")),s=g.validateRecording(d);
console.log(g.shifts[s.id].name+" · "+s.t+" 轮 · "+g.score(s)+"/"+s.jobs.length+" 单 · "+(g.ended(s)?"收班":"进行中"));
