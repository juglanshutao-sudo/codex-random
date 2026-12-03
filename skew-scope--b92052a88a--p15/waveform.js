"use strict";
// A VCD trace of one probe. The low phase exposes inputs; the rising edge latches acc.
function waveform(run,i,j) {
  if(!Number.isInteger(i)||!Number.isInteger(j)||i<0||i>=run.config.A.length||
      j<0||j>=run.config.B[0].length)throw Error("PE 坐标越界");
  const widths={clk:1,tick:32,a_valid:1,a_row:3,a_k:3,a_value:12,
    b_valid:1,b_k:3,b_col:3,b_value:12,ideal_valid:1,ideal_k:3,cross_k:1,mac_en:1,acc:32};
  const lines=["$version Skew Scope $end","$timescale 1ns $end",
    "$comment Tick "+run.start+" begins at 0 ns. Each tick spans 10 ns; the rising edge latches acc. $end",
    "$scope module PE_"+i+"_"+j+" $end"];
  for(const [key,width] of Object.entries(widths)){
    const type=key==="tick"||key==="acc"?"integer":"wire";
    lines.push("$var "+type+" "+width+" "+key+" "+key+" $end");
  }
  lines.push("$upscope $end","$enddefinitions $end");
  function signal(key,value) {
    const width=widths[key];
    if(width===1){lines.push(String(Number(value))+key);return;}
    const bits=value==null?"x":BigInt.asUintN(width,BigInt(value)).toString(2).padStart(width,"0");
    lines.push("b"+bits+" "+key);
  }
  for(const frame of run.frames){
    const c=frame.cells[i][j],base=(frame.t-run.start)*10;
    lines.push("#"+base);
    const inputs={clk:0,tick:frame.t,a_valid:!!c.a,a_row:c.a?.i,a_k:c.a?.k,a_value:c.a?.value,
      b_valid:!!c.b,b_k:c.b?.k,b_col:c.b?.j,b_value:c.b?.value,ideal_valid:c.expectedK!==null,
      ideal_k:c.expectedK,cross_k:c.kind==="cross",mac_en:c.product!==null,acc:c.before};
    for(const [key,v] of Object.entries(inputs))signal(key,v);
    lines.push("#"+(base+5));signal("clk",1);signal("acc",c.acc);
  }
  lines.push("#"+(run.frames.length*10));signal("clk",0);
  return lines.join("\n")+"\n";
}
if(typeof module!=="undefined" && module.exports)module.exports=waveform;
