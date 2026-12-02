'use strict';

const Shaper = (() => {
  const methods = ['M1', 'kfb', 'k2tog'];
  const defaults = {name:'双麻花衣片', old:24, target:27, edges:1, motifs:'6–9, 15–18', method:'kfb'};
  function integer(value, low, high, label) {
    if (!['number','string'].includes(typeof value) || !/^\d+$/.test(String(value).trim())) {
      throw Error(label+'须填写整数。');
    }
    const n=Number(value);
    if (!Number.isSafeInteger(n) || n<low || n>high) throw Error(label+'须在 '+low+' 到 '+high+' 之间。');
    return n;
  }
  function prepare(raw) {
    if (!raw || typeof raw!=='object' || Array.isArray(raw)) throw Error('纸样需要一组参数。');
    const old=integer(raw.old,1,400,'原行针数'), target=integer(raw.target,1,800,'目标针数');
    const edges=integer(raw.edges,0,Math.floor(old/2),'每端边针数');
    const {method}=raw;
    if (!methods.includes(method)) throw Error('请选择 M1、kfb 或 k2tog。');
    if (typeof raw.motifs!=='string' || raw.motifs.length>2000) throw Error('花样区间请用短横线和逗号填写。');
    if (typeof raw.name!=='string' || raw.name.length>60) throw Error('纸样名称限 60 个字符。');
    const name=raw.name.trim() || '未命名衣片';
    const motifs=raw.motifs.trim();
    const kinds=Array(old+1).fill('knit');
    for (let i=1;i<=edges;i++) kinds[i]=kinds[old-i+1]='edge';
    if (motifs) for (const part of motifs.split(/[,，、]/)) {
      const m=part.trim().match(/^(\d+)(?:\s*[-–—~～至]\s*(\d+))?$/);
      if (!m) throw Error('花样区间格式有误。例如 6–9, 15–18；单针可只写一个数。');
      const a=Number(m[1]), b=m[2]?Number(m[2]):a;
      if (a<1 || b>old || a>b) throw Error('花样区间须由小到大，且在 1–'+old+' 针内。');
      for (let i=a;i<=b;i++) if (kinds[i]!=='edge') kinds[i]='motif';
    }
    if (method==='k2tog'?target>old:target<old) throw Error('目标方向与手法不符。加针选 M1 或 kfb，减针选 k2tog。');
    return {config:{name,old,target,edges,motifs,method},kinds};
  }
  function choose(config,kinds) {
    const {old,target,method}=config;
    const count=Math.abs(target-old);
    const stride=method==='k2tog'?2:1;
    const legal=Array.from({length:old+2},(_,i)=>i>0 && kinds[i]==='knit' && (method==='kfb' || kinds[i+1]==='knit'));
    let capacity=0;
    for (let i=1;i<=old;i++) if (legal[i]) { capacity++; i+=stride-1; }
    if (count>capacity) {
      const limit=old+(method==='k2tog'?-capacity:capacity);
      throw Error('本行最多可做 '+capacity+' 次 '+method+'，所填目标需要 '+count+' 次。请把目标调至 '+Math.min(old,limit)+'–'+Math.max(old,limit)+' 针，或缩短保留区间。');
    }
    if (count===0) return {anchors:[],capacity,score:0};
    const decision=[];
    let next=new Float64Array(old+3);
    for (let j=count-1;j>=0;j--) {
      const cost=new Float64Array(old+3).fill(Infinity), take=new Uint8Array(old+1);
      for (let i=old;i>=1;i--) {
        const error=(2*i-(method==='kfb'?1:0))*count-(2*j+1)*old;
        const chooseHere=legal[i]?error*error+next[i+stride]:Infinity;
        if (Number.isFinite(chooseHere) && chooseHere<=cost[i+1]) {
          cost[i]=chooseHere; take[i]=1;
        } else cost[i]=cost[i+1];
      }
      next=cost; decision[j]=take;
    }
    const anchors=[];
    for(let j=0,i=1;j<count;j++,i+=stride) {
      while (!decision[j][i]) i++;
      anchors.push(i);
    }
    return {anchors,capacity,score:next[1]/(4*count*count)};
  }
  function plan(raw) {
    const {config,kinds}=prepare(raw), distribution=choose(config,kinds);
    const anchors=new Set(distribution.anchors), {old,target,method}=config;
    const units=[], steps=[], oldToNew=Array.from({length:old},()=>[]), newToOld=[];
    let cursor=0;
    function emit(type,inputs,quantity,after=null) {
      const outputs=Array.from({length:quantity},()=>++cursor);
      for (const i of inputs) oldToNew[i-1].push(...outputs);
      for (const _ of outputs) newToOld.push(inputs.slice());
      units.push({type,inputs,outputs,after});
      const prev=steps.at(-1);
      if (['edge','motif','knit'].includes(type) && prev?.type===type) {
        prev.inputs.push(...inputs); prev.outputs.push(...outputs);
      } else steps.push({type,inputs:inputs.slice(),outputs:outputs.slice(),after});
    }
    for (let i=1;i<=old;i++) {
      if (anchors.has(i) && method==='k2tog') { emit(method,[i,i+1],1); i++; }
      else if (anchors.has(i) && method==='kfb') emit(method,[i],2);
      else { emit(kinds[i],[i],1); if (method==='M1' && anchors.has(i)) emit('M1',[],1,i); }
    }
    const consumed=steps.reduce((sum,s)=>sum+s.inputs.length,0);
    if(consumed!==old || cursor!==target) throw Error('针数校验失败。');
    return {config,...distribution,consumed,produced:cursor,kinds:kinds.slice(1),units,steps,oldToNew,newToOld};
  }
  const range=a=>a.length===0?'—':a.length===1?String(a[0]):a[0]+'–'+a.at(-1);
  function instruction(s) {
    const n=s.inputs.length;
    return ({edge:'按原图解织 '+n+' 针边针',motif:'按花样织 '+n+' 针',knit:'织 '+n+' 针下针',kfb:'前后针加 1 针',M1:'挑横线加 1 针',k2tog:'下针两针并一针'})[s.type];
  }
  return {defaults,methods,plan,instruction,range};
})();
if (typeof module!=='undefined') module.exports=Shaper;
