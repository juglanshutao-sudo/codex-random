const M=require('./model')
const fails=msg=>{console.error(msg);process.exit(2)}
if (process.argv.includes('--help')) {
  console.log('node inspect.cjs [幅比0.12–0.48] [采样分钟15/45/75] [缺口分钟0/120] [种子整数] [局部增水0/1]\n输出原始观测、数值真值、逐方法极值和配对结果 JSON。')
  process.exit(0)
}
const raw=process.argv.slice(2)
if (raw.length>5) fails('过多参数。运行 --help 查看用法。')
const [b=.32,cadence=45,gap=120,seed=13,anomaly=0]=raw.map(Number)
if (!(b>=.12 && b<=.48 && [15,45,75].includes(cadence) && [0,120].includes(gap) && Number.isSafeInteger(seed) && seed>=0 && seed<=0xffffffff && [0,1].includes(anomaly))) fails('输入超出范围。运行 --help 查看用法。')
const run=M.run({b,cadence,gap,seed,anomaly:!!anomaly})
console.log(JSON.stringify(run,null,2))
