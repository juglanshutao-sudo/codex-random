const fs=require("node:fs");
const R=require("../engine");
try{
  if(!process.argv[2]) throw Error("用法：node checks/verify.cjs 航簿.json");
  const log=R.verify(JSON.parse(fs.readFileSync(process.argv[2],"utf8")));
  console.log(R.days[log.day].title,log.result.status,log.result.t+" 刻");
}catch(e){console.error(e.message);process.exitCode=1;}
