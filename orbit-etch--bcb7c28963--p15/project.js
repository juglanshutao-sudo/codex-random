export const PLATES = ['tidebook','burr','ribbon'];
export const LETTERS = 'ABCD';
export function fresh(plate) {
  return {format:'orbit-etch',version:1,...structuredClone(plate),density:2,exposure:1};
}
const numeric = (v,min,max) => typeof v==='number' && Number.isFinite(v) && v>=min && v<=max;
function matrix(v, rows, cols, min,max) {
  return Array.isArray(v) && v.length===rows && v.every(row=>Array.isArray(row) &&
    row.length===cols && row.every(n=>numeric(n,min,max)));
}
export function validate(p) {
  if(!p || p.format!=='orbit-etch' || p.version!==1) throw Error('需要 Orbit Etch v1 工程文件。');
  if(!PLATES.includes(p.id) || typeof p.name!=='string' || !p.name.trim() || p.name.length>60)
    throw Error('印版编号或名称无效。');
  if(!Number.isInteger(p.seed) || !numeric(p.seed,0,4294967295)) throw Error('种子须为 0 至 4294967295 的整数。');
  if(!matrix(p.weights,4,4,0,99)) throw Error('每个转移权重须为 0 至 99 的数值。');
  p.weights.forEach((row,i)=>{if(!row.some(n=>n>0))throw Error('转移矩阵的 '+LETTERS[i]+' 行至少需要一个正权重。');});
  if(!matrix(p.maps,4,6,-4,4)) throw Error('变换的六个系数须在 −4 至 4 之间。');
  p.maps.forEach(([a,b,c,d],i)=>{
    const s=a*a+b*b+c*c+d*d, det=a*d-b*c;
    const norm=Math.sqrt((s+Math.sqrt(Math.max(0,s*s-4*det*det)))/2);
    if(norm>=.99) throw Error('变换 '+LETTERS[i]+' 的最大伸缩率须小于 0.99。请减小线性系数。');
  });
  if(!Array.isArray(p.bounds)||p.bounds.length!==4||!p.bounds.every(n=>numeric(n,-20,20)) ||
    p.bounds[2]-p.bounds[0]<.1 || p.bounds[3]-p.bounds[1]<.1) throw Error('取景边界无效。');
  if(!Array.isArray(p.inks)||p.inks.length!==3||![p.paper,...p.inks].every(h=>typeof h==='string' && /^#[0-9a-f]{6}$/i.test(h)))
    throw Error('纸张与三层墨色须为六位十六进制颜色。');
  if(!numeric(p.density,.5,4) || !numeric(p.exposure,.35,1.8)) throw Error('密度或曝光超出可调范围。');
  const keys=['format','version','id','name','seed','bounds','paper','inks','maps','weights','density','exposure'];
  return Object.fromEntries(keys.map(k => [k,structuredClone(p[k])]));
}
