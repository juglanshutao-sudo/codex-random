#!/usr/bin/env node
const fs=require("node:fs"),readline=require("node:readline/promises"),P=require("./engine.js");
const args=process.argv.slice(2),isReplay=args[0]==="--replay";
const save=(isReplay?args[1]:args[0])||"last-post-save.json";

function epilogue(s){
  if(!s.done)return;
  const e=P.ending(s);console.log("\n"+e.title+"\n"+e.text);
  P.book.letters.forEach((l,i)=>console.log(l.name+"｜"+(s.mail[i]==="missed"?l.missed:l[s.mail[i]+"Text"])));
}
function readRun(){
  const final=P.restore(fs.readFileSync(save,"utf8"));let s=P.fresh();
  for(const id of final.log){
    const a=P.options(s).find(o=>o.id===id),next=P.act(s,id);
    console.log(P.clock(s.time)+" → "+P.clock(next.time)+"　"+a.label+"\n"+P.receipt(s,a,next));s=next;
  }
  epilogue(s);
}
async function play(){
  if(isReplay){readRun();return;}
  let s=fs.existsSync(save)?P.restore(fs.readFileSync(save,"utf8")):P.fresh();
  const rl=readline.createInterface({input:process.stdin,output:process.stdout});
  try{
    while(!s.done){
      const loc=P.book.scene(s),opts=P.options(s);
      console.log("\n"+P.clock(s.time)+"｜"+loc.name+" · "+loc.title+"\n"+loc.desc+"\n"+loc.detail);
      console.log(P.book.letters.map((l,i)=>l.name+" "+P.clock(l.due)+" ["+s.mail[i]+"]").join(" / "));
      opts.forEach((a,i)=>console.log((i+1)+". "+a.label+" · "+a.sub+" → "+P.clock(a.at)+" "+P.forecast(s,a).join(" · ")));
      const answer=await rl.question("行动编号，q 暂停 > ");
      if(answer.trim()==="q")break;
      const a=opts[Number(answer.trim())-1];if(!a)continue;
      const prev=s;s=P.act(s,a.id);console.log(P.receipt(prev,a,s));
      fs.writeFileSync(save+".tmp",P.archive(s));fs.renameSync(save+".tmp",save);
    }
    epilogue(s);
  }finally{rl.close();}
}
play().catch(e=>{console.error(e.message);process.exitCode=1;});
