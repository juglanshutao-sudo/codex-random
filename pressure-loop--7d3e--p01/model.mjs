export function analyze(text, limitError, limitGap) {
  const number=/^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:e[+-]?\d+)?$/i;
  const valid=s=>s.length<=128&&number.test(s)&&Number.isFinite(Number(s))&&Math.abs(Number(s.toLowerCase().split('e')[1]??0))<=400;
  const decimal=s=>{
    const [mantissa,exp='0']=s.toLowerCase().split('e');
    return { value:BigInt(mantissa.replace('.','')), power:Number(exp)-(mantissa.split('.')[1]?.length??0) };
  };
  const limits=[String(limitError),String(limitGap)];
  if(!limits.every(valid)||limits.some(s=>decimal(s).value<0n)) throw Error('阈值必须是非负数字，且在支持的数值范围内。');
  if (text.length>100000) throw Error('输入太长，请缩减至 100 KB 以内。');
  const lines=text.replace(/^\uFEFF/,'').split(/\r?\n/).map((v,i)=>[v.trim(),i+1]).filter(([v])=>v);
  const sep=lines[0]?.[0].includes('\t')?'\t':',';
  const parts=v=>v.split(sep).map(s=>s.trim());
  if (parts(lines[0]?.[0]??'').join(',').toLowerCase()!=='reference,up,down') throw Error('首行应为 reference,up,down（或用制表符分隔）。');
  if(lines.length<3||lines.length>201) throw Error('请输入 2 到 200 个配对点。');
  const rows=[],exact=[];
  for(const [v,line] of lines.slice(1)){
    const p=parts(v); if(p.length!==3||p.some(s=>!valid(s))) throw Error('第 '+line+' 行应有三个有限十进制数字。');
    const [x,up,down]=p.map(Number);
    if(rows.length&&x<=rows.at(-1).x) throw Error('第 '+line+' 行的参考值必须比上一点高，不允许重复。');
    const eu=up-x,ed=down-x,gap=Math.abs(up-down);
    if(![eu,ed,gap].every(Number.isFinite)) throw Error('第 '+line+' 行计算超出数值范围。');
    rows.push({x,up,down,eu,ed,gap});
    exact.push(p.map(decimal));
  }
  const span=rows.at(-1).x-rows[0].x;
  if(!Number.isFinite(span)||span<=0) throw Error('参考点跨度无效。');
  const percent=v=>v/span*100;
  // Compare 100 × |difference| and limit × span on integer decimal scales.
  // Binary floats remain for plotting, not for declaring a point over threshold.
  const power=Math.min(...exact.flat().map(v=>v.power));
  const scaled=exact.map(row=>row.map(v=>v.value*10n**BigInt(v.power-power)));
  const exactSpan=scaled.at(-1)[0]-scaled[0][0];
  const [el,gl]=limits.map(decimal);
  const abs=n=>n<0n?-n:n;
  const over=(v,l)=>l.power<0
    ? 100n*v*10n**BigInt(-l.power)>l.value*exactSpan
    : 100n*v>l.value*exactSpan*10n**BigInt(l.power);
  let maxError={at:rows[0].x,value:-1,percent:-1},maxGap={...maxError},overError=0,overGap=0;
  for(const [i,{x,eu,ed,gap}] of rows.entries()){
    const e=Math.max(Math.abs(eu),Math.abs(ed)), ep=percent(e),gp=percent(gap);
    if(![ep,gp].every(Number.isFinite)||![limitError,limitGap].every(n=>Number.isFinite(n/100*span))) throw Error('相对跨度或阈值换算超出数值范围。');
    if(e>maxError.value)maxError={at:x,value:e,percent:ep};
    if(gap>maxGap.value)maxGap={at:x,value:gap,percent:gp};
    const [a,u,d]=scaled[i], du=abs(u-a),dd=abs(d-a);
    if(over(du>dd?du:dd,el))overError++;
    if(over(abs(u-d),gl))overGap++;
  }
  return {rows,span,maxError,maxGap,overError,overGap,endpointOffsets:[rows[0].down-rows[0].up,rows.at(-1).down-rows.at(-1).up]};
}
