#!/usr/bin/env node
const fs=require("node:fs"),readline=require("node:readline/promises"),P=require("./engine.js");
const arg=process.argv.slice(2),save=arg[0]||"last-post-save.json";
async function play(){
  let s=fs.existsSync(save)?P.restore(fs.readFileSync(save,"utf8")):P.fresh();
  const rl=readline.createInterface({input:process.stdin,output:process.stdout});
  try{
    while(!s.done){
      const loc=P.book.places[s.place],opts=P.options(s);
      console.log("\n"+P.clock(s.time)+"｜"+loc.name+" · "+loc.title+"\n"+loc.desc+"\n"+loc.detail);
      console.log(P.book.letters.map((l,i)=>l.name+" "+P.clock(l.due)+" ["+s.mail[i]+"]").join(" / "));
      opts.forEach((a,i)=>console.log((i+1)+". "+a.label+" · "+a.sub+" → "+P.clock(a.at)));
      const answer=await rl.question("行动编号，q 暂停 > ");
      if(answer.trim()==="q")break;
      const a=opts[Number(answer.trim())-1];if(!a)continue;
      const prev=s;s=P.act(s,a.id);console.log(P.receipt(prev,a,s));fs.writeFileSync(save+".tmp",P.archive(s));fs.renameSync(save+".tmp",save);
    }
    if(s.done){const e=P.ending(s);console.log("\n"+e.title+"\n"+e.text);P.book.letters.forEach((l,i)=>console.log(l.name+"｜"+(s.mail[i]==="missed"?l.missed:l[s.mail[i]+"Text"])));}
  }finally{rl.close();}
}
play().catch(e=>{console.error(e.message);process.exitCode=1;});
