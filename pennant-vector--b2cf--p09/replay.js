/* Offline marshal: rebuild every turn from a shareable action log. */
const fs=require("node:fs"), E=require("./engine"),tracks=require("./tracks");
if(process.argv.length!==3){console.error("Usage: node replay.js path/to/run.json");process.exit(2);}
try{
  const file=process.argv[2];
  if(fs.statSync(file).size>150000) throw Error("记录文件过大");
  const rec=JSON.parse(fs.readFileSync(file,"utf8")), {t,frames}=E.replay(tracks,rec);
  console.log(t.name,"·",rec.course);
  console.log("拍  加速度    速度      位置          穿门        状态");
  frames.forEach((f,i)=>{
    const s=f.state,pair=v=>"("+v.map(x=>+x.toFixed(3)).join(",")+")";
    const gates=f.gates.map(g=>"G"+g.stage+(g.lock?"/"+g.lock:"")).join(" ");
    console.log(String(i).padStart(2,"0"),(i?pair(rec.actions[i-1]):"—").padEnd(8),pair([s.vx,s.vy]).padEnd(8),pair([s.x,s.y]).padEnd(12),gates.padEnd(10),s.status);
  });
}catch(error){console.error("记录校验失败。",error.message);process.exitCode=1;}
