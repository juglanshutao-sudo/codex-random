export const SIGNS=['日轮','新月','星芒','慧眼']
export const RULES=['deal','lift','swap','offset']
function integer(n,lower,upper,label) {
  if (!Number.isInteger(n)||n<lower||n>upper) throw new Error(label+'超出范围')
}
export function prepare(k,cut,dealt,rule='deal') {
  integer(k,2,4,'符印种数')
  const n=k*4
  integer(cut,0,n-1,'切点')
  integer(dealt,0,n,'分牌数')
  if (!RULES.includes(rule)) throw new Error('未知准备规则')
  const order=Array.from({length:n},(_,i)=>(i+cut)%n)
  if (rule==='swap') [order[0],order[1]]=[order[1],order[0]]
  const left=order.slice(0,dealt), right=order.slice(dealt)
  if (rule!=='lift') left.reverse()
  return {left,right}
}
export function trace({k,cut,dealt,rule,moves},count) {
  const {left,right}=prepare(k,cut,dealt,rule)
  const out=[]
  if (typeof moves!=='string'||moves.length>k*4||/[^LR]/.test(moves)) throw new Error('取牌序列无效')
  if (count===undefined) count=moves.length
  integer(count,0,moves.length,'步数')
  for (let n=0;n<count;n++){
    const packet=moves[n]==='L'?left:right
    if (!packet.length) throw new Error('第 '+(n+1)+' 手从空叠取牌')
    out.push(packet.shift())
  }
  return {left,right,out}
}
export function groups(record) {
  const {out}=trace(record), k=record.k
  const offset=record.rule==='offset'?1:0
  const aligned=out.slice(offset).concat(out.slice(0,offset))
  return Array.from({length:Math.floor(aligned.length/k)},(_,i)=>{
    const ids=aligned.slice(i*k,(i+1)*k)
    return {ids,good:new Set(ids.map(id=>id%k)).size===k}
  })
}
export function check(input) {
  if (!input || Array.isArray(input) || typeof input!=='object'||input.format!=='shuffle-oath/1')
    throw new Error('请选择错洗牌局 v1 格式的局谱')
  const {format,k,cut,dealt,rule,moves,prediction}=input
  const record={format,k,cut,dealt,rule,moves,prediction}
  if (!['all','repeat'].includes(prediction)) throw new Error('缺少有效的揭示前预测')
  trace(record)
  if (moves.length!==k*4) throw new Error('局谱没有记满所有手')
  return record
}
export function counter(record,rule) {
  if (!RULES.slice(1).includes(rule)) throw new Error('未知反事实')
  return check({...record,rule})
}

// Exhaust all order-preserving merges for the same packets. For equal distance,
// keep the first in L-before-R lexicographic order for repeatable certificates.
export function nearestFailure(record,rule) {
  check(record)
  if(!RULES.slice(1).includes(rule))throw new Error('请选择一种反事实准备')
  let witness=null,firstGroup=null,distance=Infinity,examined=0,failures=0
  function visit(prefix,left,right,diff) {
    if(left||right) {
      if(left)visit(prefix+'L',left-1,right,diff+Number(record.moves[prefix.length]!=='L'))
      if(right)visit(prefix+'R',left,right-1,diff+Number(record.moves[prefix.length]!=='R'))
      return
    }
    examined++
    const attempt={...record,rule,moves:prefix}
    const bad=groups(attempt).findIndex(group=>!group.good)
    if(bad<0)return
    failures++
    if(diff<distance){distance=diff;witness=attempt;firstGroup=bad+1}
  }
  visit('',record.dealt,record.k*4-record.dealt,0)
  return {examined,failures,witness,firstGroup,distance:witness?distance:null}
}
