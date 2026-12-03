'use strict';
const Orbit = (() => {
  const letter = k => String.fromCharCode(65+k);
  const xy = (p,i) => [i%p.w,Math.floor(i/p.w)];
  const coord = (p,i) => letter(i%p.w)+(Math.floor(i/p.w)+1);
  function partner(p,i,k) {
    const [x,y]=xy(p,i), [cx,cy]=p.cores[k], a=cx-x,b=cy-y;
    return a<0||b<0||a>=p.w||b>=p.h ? -1 : b*p.w+a;
  }
  function base(p) {
    const a=Array(p.w*p.h).fill(-1);
    p.cores.forEach(([x,y],k)=>{
      for(let j=Math.floor(y/2);j<=Math.ceil(y/2);j++)
        for(let i=Math.floor(x/2);i<=Math.ceil(x/2);i++){
          const t=j*p.w+i;
          if(a[t]!==-1) throw Error('重叠星核');
          a[t]=k;
        }
    });
    return a;
  }
  function neighbors(p,i){
    const [x,y]=xy(p,i), out=[];
    if(x) out.push(i-1);
    if(x+1<p.w) out.push(i+1);
    if(y) out.push(i-p.w);
    if(y+1<p.h) out.push(i+p.w);
    return out;
  }
  function check(p,a,connected=true){
    if(a.length!==p.w*p.h||a.some(k=>!Number.isInteger(k)||k<0||k>=p.cores.length)) return '仍有格子尚未归属。';
    const seed=base(p);
    for(let i=0;i<a.length;i++){
      if(seed[i]>=0&&seed[i]!==a[i])return '星核接触格归属错误：'+coord(p,i);
      if(a[partner(p,i,a[i])]!==a[i])return '半转对应格不属于同一星核：'+coord(p,i);
    }
    if(connected) for(let k=0;k<p.cores.length;k++){
      const reach=new Set([a.indexOf(k)]);
      for(const t of reach) for(const j of neighbors(p,t)) if(a[j]===k)reach.add(j);
      if(reach.size!==a.filter(x=>x===k).length)return '星核 '+letter(k)+' 的领地被分隔。';
    }
    return null;
  }
  // Each branch assigns a cell and its half-turn image. Connectivity is tested on complete covers.
  function solve(p,marks=base(p),limit=2,connected=true){
    const a=base(p), sols=[];
    for(let i=0;i<a.length;i++){
      const k=marks[i];if(k===-1)continue;
      if(!Number.isInteger(k)||k<0||k>=p.cores.length)return [];
      const j=partner(p,i,k);
      if(j<0||(a[j]!==-1&&a[j]!==k)||(a[i]!==-1&&a[i]!==k))return [];
      a[i]=a[j]=k;
    }
    function search(){
      if(sols.length>=limit)return;
      let pick=-1,best=null;
      for(let i=0;i<a.length;i++)if(a[i]===-1){
        const options=[];
        for(let k=0;k<p.cores.length;k++){const j=partner(p,i,k);if(j>=0&&a[j]===-1)options.push([k,j]);}
        if(!options.length)return;
        if(best===null||options.length<best.length){pick=i;best=options;}
      }
      if(pick<0){if(!check(p,a,connected))sols.push(a.slice());return;}
      for(const [k,j] of best){
        a[pick]=a[j]=k;search();a[pick]=a[j]=-1;
        if(sols.length>=limit)return;
      }
    }
    search();return sols;
  }
  function move(p,a,i,k){
    const seeds=base(p);
    if(seeds[i]!==-1)return {error:'星核接触格已锁定。'};
    if(k<0){
      if(a[i]<0)return {error:'这格已经是空白。'};
      const b=a.slice();b[partner(p,i,a[i])]=b[i]=-1;return {board:b};
    }
    const j=partner(p,i,k);
    if(j<0)return {error:coord(p,i)+' 绕 '+letter(k)+' 半转会飞出边界。'};
    if(seeds[j]>=0&&seeds[j]!==k)return {error:'对应格 '+coord(p,j)+' 接触星核 '+letter(seeds[j])+'。'};
    if(a[i]===k&&a[j]===k)return {error:'这对格已认领。'};
    const b=a.slice();
    for(const t of [i,j])if(b[t]>=0)b[partner(p,t,b[t])]=b[t]=-1;
    b[i]=b[j]=k;return {board:b};
  }
  // Walk unrestricted blank cells as well as a core's own marks. If they still
  // cannot reach the core, every way of filling the blanks is cut off too.
  function barrier(p,a){
    const seeds=base(p);
    for(let k=0;k<p.cores.length;k++){
      const root=seeds.indexOf(k);
      function flood(start){
        const region=new Set([start]);
        for(const t of region)for(const j of neighbors(p,t))
          if(a[j]===-1||a[j]===k)region.add(j);
        return region;
      }
      const connected=flood(root),outside=a.findIndex((v,i)=>v===k&&!connected.has(i));
      if(outside<0)continue;
      const island=[...flood(outside)],walls=new Set();
      for(const t of island)for(const j of neighbors(p,t))if(a[j]!==k&&a[j]!==-1)walls.add(j);
      return {type:'cut',k,root,outside,island,walls:[...walls]};
    }
    return null;
  }
  function candidates(p,a,i){
    const available=[],excluded=[];
    p.cores.forEach((_,k)=>{
      const j=partner(p,i,k);
      if(j<0)excluded.push(letter(k)+' 越界');
      else if(a[j]>=0&&a[j]!==k)excluded.push(letter(k)+' 的对应格 '+coord(p,j)+' 已属 '+letter(a[j]));
      else available.push(k);
    });
    return {i,available,excluded};
  }
  // Called only for a locally possible assignment rejected by the exact solver.
  // An empty-domain leaf or a concrete separating frontier ends every branch.
  function refutation(p,a){
    const cut=barrier(p,a);
    if(cut)return cut;
    let pivot=null;
    for(let i=0;i<a.length;i++)if(a[i]<0){
      const c=candidates(p,a,i);
      if(!c.available.length)return {type:'blocked',...c};
      if(!pivot||c.available.length<pivot.available.length)pivot=c;
    }
    if(!pivot)throw Error('不能反证合法终局');
    const branches=pivot.available.map(k=>{
      const b=a.slice(),j=partner(p,pivot.i,k);
      b[pivot.i]=b[j]=k;
      return {k,j,child:refutation(p,b)};
    });
    return {type:'split',...pivot,branches};
  }
  function proofLeaves(p,board,proof){
    const start=board.slice(),rootPair=[proof.i,partner(p,proof.i,proof.k)];
    rootPair.forEach(i=>start[i]=proof.k);
    const found=[];
    const coords=indices=>indices.map(i=>coord(p,i)).join('、');
    function walk(node,a,steps){
      if(node.type==='split'){
        const domain=coord(p,node.i)+' 只可选 '+node.available.map(letter).join('、')+'（'+node.excluded.join('；')+'）。';
        for(const {k,j,child} of node.branches){
          const b=a.slice();b[node.i]=b[j]=k;
          walk(child,b,[...steps,domain+'试 '+letter(k)+'，配对 '+coords([node.i,j])+'。']);
        }
      }else{
        const conclusion=node.type==='cut'
          ? '即使走过空格，'+letter(node.k)+' 的 '+coord(p,node.outside)+' 也到不了核接触格 '+coord(p,node.root)+'。从它可到 '+coords(node.island)+'；四邻出口遇棋盘边界或被 '+node.walls.map(i=>coord(p,i)+'('+letter(a[i])+')').join('、')+' 占住。'
          : coord(p,node.i)+' 没有可用星核：'+node.excluded.join('；')+'。';
        found.push({board:a,steps,conclusion,leaf:node,rootPair});
      }
    }
    walk(proof.tree,start,['假设 '+coords(rootPair)+' 属 '+letter(proof.k)+'。']);
    return found;
  }
  function hint(p,a){
    if(!solve(p,a,1).length)return {kind:'conflict',text:'当前标记无法延伸成合法解。撤销一步，或擦除可疑的标记对后重试。'};
    let choice=null;
    for(let i=0;i<a.length;i++)if(a[i]<0){
      const possible=[],reasons=[],nonlocal=[];
      for(let k=0;k<p.cores.length;k++){
        const j=partner(p,i,k);
        if(j<0){reasons.push(letter(k)+' 的对应格越界');continue;}
        if(a[j]>=0&&a[j]!==k){reasons.push(letter(k)+' 会占用 '+coord(p,j)+'（'+letter(a[j])+'）');continue;}
        const trial=a.slice();trial[i]=k;
        if(solve(p,trial,1).length)possible.push(k);
        else {nonlocal.push(k);reasons.push(letter(k)+' 的反证见下方逐步推演');}
      }
      if(possible.length===1){
        const k=possible[0],j=partner(p,i,k);
        const candidate={kind:'forced',i,j,k,reasons,nonlocal,proofs:[],text:coord(p,i)+' 与 '+coord(p,j)+' 必属星核 '+letter(k)+'。'};
        if(!nonlocal.length)return candidate;
        choice=choice||candidate;
      }
    }
    if(choice){
      choice.proofs=choice.nonlocal.map(k=>{
        const trial=a.slice(),i=choice.i;trial[i]=trial[partner(p,i,k)]=k;
        return {i,k,tree:refutation(p,trial)};
      });
      return choice;
    }
    return {kind:a.includes(-1)?'open':'done',text:a.includes(-1)?'目前存在多解，各空格均有至少两种合法归属。':'所有格均已归属，可以交卷。'};
  }
  return {letter,xy,coord,partner,base,neighbors,check,solve,move,hint,proofLeaves};
})();
if(typeof module!=='undefined')module.exports=Orbit;
