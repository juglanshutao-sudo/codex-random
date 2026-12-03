import {N, adjacent, corners, coord, line, targets} from './engine.mjs';
const onEdge=i=>i<N||i>=N*(N-1)||i%N===0||i%N===N-1;
const routeText=path=>path.map(coord).join(' → ');

export function openPassage(board) {
  // For an enclosure, white pieces and empty cells form the passable region.
  // Start with the king. If its pocket is sealed, an outside defender can still
  // refute a win. Each connected component needs to be searched only once.
  const king=board.indexOf('K'), roots=[king];
  board.forEach((p,i)=>{if(p==='D')roots.push(i);});
  const parent=Array(board.length).fill(-1);
  for(const root of roots) {
    if(root<0||parent[root]!==-1)continue;
    const queue=[root];
    parent[root]=root;
    for(let n=0;n<queue.length;n++) {
      const i=queue[n];
      if(onEdge(i)) {
        const path=[i];
        while(path.at(-1)!==root)path.push(parent[path.at(-1)]);
        return path.reverse();
      }
      for(const next of adjacent(i)) {
        if(board[next]==='A'||parent[next]!==-1)continue;
        parent[next]=i;queue.push(next);
      }
    }
  }
  return [];
}
function nearestCornerLine(board,king) {
  const legal=targets(board,king);
  const options=corners.filter(i=>legal.includes(i)).map(i=>line(king,i));
  return options.sort((a,b)=>a.length-b.length)[0]??[];
}
export function explanation(start,state) {
  if(!['ring','escape'].includes(start)||state.from===undefined)return null;
  if(state.result?.reason==='ring') {
    const wall=state.result.cells;
    const lead=wall.includes(state.to)?coord(state.to)+' 封住缺口。':'落子后包围成立。';
    return {title:'围圈闭合', text:lead+wall.length+' 枚攻子围住全部守方，通往边线的线路已断。',path:[]};
  }
  if(state.result?.reason==='escape') {
    const path=state.result.cells;
    return {title:'已进入角堡',text:routeText(path)+'。终点 '+coord(state.to)+' 是角堡。',path:[]};
  }
  if(state.result)return null;
  if(start==='ring') {
    const path=openPassage(state.board);
    if(!path.length)return null;
    const source=state.board[path[0]]==='K'?'王':'守军';
    return {title:'围圈仍有通道',text:source+ '可连通边线，逐格经过 '+routeText(path)+'。',path};
  }
  const king=state.board.indexOf('K');
  if(!onEdge(king))return null;
  const path=nearestCornerLine(state.board,king);
  return {title:'王在边线',text:coord(king)+' 是普通边格。'+(path.length?'当前通往角堡的直线为 '+routeText(path)+'。接下来由'+(state.side==='A'?'攻方':'守方')+'行棋。':'通往角堡的直线已受阻。'),path};
}

export function direction(i,j) {
  return ({[-N]:'n',[N]:'s',[-1]:'w',[1]:'e'})[j-i];
}
