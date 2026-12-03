"use strict";
const readline=require("node:readline");
const g=require("./engine.js"),r=require("./routes.js");
const index=Number(process.argv[2]||1)-1;
if(!Number.isInteger(index)||!g.acts[index]){console.error("用法：node terminal.cjs 1 [safe|high|miss]");process.exit(1);}
const record=process.argv[3];let s=g.start(index);
function print(){
  const a=g.acts[s.act];
  console.log("\n"+a.part+" · "+a.name+"　已走 "+s.beat+"/"+a.limit+" 拍　"+g.station(s.pos)+"　手中 "+(s.held?g.motifs[s.held][1]:"空"));
  s.plates.forEach((p,i)=>console.log((i===s.pos?"> ":"  ")+g.station(i)+" "+g.motifs[p.id][0]+" "+g.motifs[p.id][1]+"　"+({rod:"在杆",hand:"在手",fed:"已送",broken:"碎盘",returned:"失单退盘"}[p.where])+(p.where==="rod"?"　速 "+p.speed+" (−"+p.decay+")　"+(p.lean?"倾，余 "+(p.grace-p.lean)+" 拍"+(p.braced?"，已托住":""):"平稳"):"")));
  a.orders.forEach(([id,who,pos,b,e])=>console.log(g.motifs[id][0]+" "+g.motifs[id][1]+" → "+g.band[who][0]+"　"+g.station(pos)+"　第 "+b+"–"+e+" 拍 · "+g.orderState(s,[id,who,pos,b,e]).reason));
  console.log(s.line);if(g.heldLost(s))console.log("T 退盘：失单退回台后，经过一拍，腾出双手。");
  if(s.ended){const c=g.curtain(s);console.log(c.title+" · "+c.score+" 分");c.reactions.forEach(row=>console.log(row.join(" / ")));}
}
print();
if(record){const seq=r[record]?.[index];if(!seq){console.error("本幕没有这份录制");process.exit(1);}for(const a of seq){s=g.step(s,a).state;print();}}
else{
  console.log("L/R 左/右　F 扶杆　T 撤盘　S 端送　W 候拍　C 全部失窗时谢幕　Q 退出，可逐拍输入或输入一串指令。");
  const rl=readline.createInterface({input:process.stdin,output:process.stdout});
  rl.on("line",line=>{for(const a of line.toUpperCase().replace(/\s/g,"")){if(a==="Q"){rl.close();return;}const result=g.step(s,a);if(!result.ok){console.log(result.message);break;}s=result.state;print();if(s.ended){rl.close();break;}}});
}
