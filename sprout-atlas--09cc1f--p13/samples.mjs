// Original hand-composed curves. Sampled vertices are used identically for
// display, intersection checks and graph reconstruction.
function ink(start,curves){
  const path=[start]
  let a=start
  for(const [u,v,b] of curves){
    for(let i=1;i<=18;i++){
      const t=i/18,s=1-t
      path.push([0,1].map(k=>s*s*s*a[k]+3*s*s*t*u[k]+3*s*t*t*v[k]+t*t*t*b[k]))
    }
    a=b
  }
  return path
}
const a=[224,191],b=[419,185]
const left=ink(a,[[[213,167],[161,155],[153,122]],[[140,78],[180,57],[213,73]],[[254,93],[277,150],a]])
const join=ink(a,[[[250,218],[272,268],[326,251]],[[365,239],[387,195],b]])
const right=ink(b,[[[441,164],[465,115],[489,108]],[[533,91],[553,116],[543,148]],[[528,186],[467,202],b]])
const single=[315,230]
const one=ink(single,[[[273,213],[225,160],[250,120]],[[268,87],[314,82],[347,104]],[[396,147],[374,205],single]])
export const samples={
  bay:{title:'双叶湾',type:'手绘残局',seeds:[a,b],moves:[{from:0,to:0,path:left,fraction:.48},{from:0,to:1,path:join,fraction:.48},{from:1,to:1,path:right,fraction:.48}],detail:'两道环线，一条弯岸。接手双方，在余下的三枝之间找出终局。'},
  leaf:{title:'一叶终手',type:'手绘残局',seeds:[single],moves:[{from:0,to:0,path:one,fraction:.48}],detail:'一个环，两个各剩一枝的种点。画出最后一手。'},
  nest:{title:'环中孤籽',type:'手绘残局',seeds:[[173,209],[328,169]],moves:[{from:0,to:0,path:ink([173,209],[[[135,120],[218,64],[334,70]],[[447,65],[506,130],[473,205]],[[431,277],[234,285],[173,209]]]),fraction:.49}],detail:'孤籽被包在环里。沿内侧接线，观察封闭区域怎样变化。'}
}
export function freeBoard(n){
  const layouts=[[],[[330,183]],[[215,176],[445,184]],[[205,212],[331,105],[453,213]],[[208,118],[422,104],[461,239],[235,251]]]
  return {title:n+' 籽开局',type:'本地双人',seeds:layouts[n],moves:[],detail:'双方交替执笔，完成最后一手的人获胜。'}
}
