"use strict";
const lab=require("./model.js");
const usage="node cli.js point|sweep [--case square|absolute|exponential|tilted|invisible] [--x -8..8] [--precision binary64|binary32] [--k 2..30] [--alpha -8..8] [--matrix | --alpha-grid]";
function main(args){
  if(args.length===0 || args.includes("--help")){console.log(usage);return;}
  const cmd=args.shift();
  if(!["point","sweep"].includes(cmd))throw Error(usage);
  const opts={case:"square",x:2,precision:"binary64",k:20,alpha:1};
  let matrix=false,alphaGrid=false;
  while(args.length){
    const key=args.shift();
    if(key==="--alpha-grid" && cmd==="sweep"){alphaGrid=true;continue;}
    if(key==="--matrix" && cmd==="sweep"){matrix=true;continue;}
    if(!["--case","--x","--precision","--alpha","--k"].includes(key)||args.length===0)throw Error(usage);
    if(key==="--k"&&cmd!=="point")throw Error("--k 仅适用于 point。");
    const value=args.shift();
    if(value.trim()==="")throw Error("参数不能为空。");
    opts[key.slice(2)]=["--x","--k","--alpha"].includes(key)?Number(value):value;
  }
  if(!Number.isInteger(opts.k)||opts.k<2||opts.k>30)throw Error("k 必须是 2 至 30 的整数。");
  if(matrix&&alphaGrid)throw Error("请选择一个扫描矩阵。");
  const single=lab.run(opts.case,opts.x,opts.precision,opts.alpha);
  if(cmd==="sweep"){process.stdout.write(lab.csv(alphaGrid?lab.alphaStudy():matrix?lab.matrix():[single]));return;}
  const {rows,...settings}=single;
  console.log(JSON.stringify({...settings,point:rows[opts.k-2]},null,2));
}
try{main(process.argv.slice(2));}catch(e){console.error("输入错误："+e.message);process.exitCode=2;}
