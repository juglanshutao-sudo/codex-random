import {directions, fruit, tilt} from './engine.mjs';

// Each report uses the same resolved occupancy as the actual tilt. In particular,
// a fruit waiting at a wall can be another fruit's stop for this prediction.
export function forecast(board, positions, dir) {
  const outcome=tilt(board,positions,dir);
  const {x:dx,y:dy}=directions[dir];
  const traces=[];
  for(const [id,from] of positions.entries()){
    if(from<0) continue;
    const to=outcome.endpoints[id],x=to%board.width,y=Math.floor(to/board.width);
    const aheadX=x+dx,aheadY=y+dy,ahead=aheadY*board.width+aheadX;
    const distance=Math.abs(x-from%board.width)+Math.abs(y-Math.floor(from/board.width));
    let stop;
    if(outcome.next[id]<0) stop='basket';
    else if(aheadX<0 || aheadY<0 || aheadX>=board.width || aheadY>=board.height) stop='edge';
    else if(board.cells[ahead]==='#') stop='hedge';
    else stop=fruit[outcome.next.indexOf(ahead)];
    traces.push({id,from,to,distance,stop});
  }
  return {dir,changed:outcome.changed,traces};
}

export function drawForecast(layer, board, prediction) {
  layer.replaceChildren();
  if(!prediction) return;
  const ns='http://www.w3.org/2000/svg';
  const svg=document.createElementNS(ns,'svg');
  svg.setAttribute('viewBox','0 0 '+board.width*100+' '+board.height*100);
  svg.setAttribute('preserveAspectRatio','none');
  for(const {id,from,to,distance} of prediction.traces){
    if(!distance) continue;
    const horizontal=directions[prediction.dir].x!==0,offset=(id-1)*11;
    const point=p=>[(p%board.width)*100+50+(horizontal?0:offset),Math.floor(p/board.width)*100+50+(horizontal?offset:0)];
    const [x,y]=point(from),[ex,ey]=point(to);
    const path=document.createElementNS(ns,'path');
    path.setAttribute('d','M'+x+' '+y+' L'+ex+' '+ey);
    path.setAttribute('class','scout-path');path.setAttribute('stroke',['#8b3f2d','#886522','#674268'][id]);
    const end=document.createElementNS(ns,'circle');end.setAttribute('cx',ex);end.setAttribute('cy',ey);
    end.setAttribute('r','8');end.setAttribute('fill','#fff9df');end.setAttribute('stroke',path.getAttribute('stroke'));end.setAttribute('stroke-width','3');
    svg.append(path,end);
  }
  layer.append(svg);
}
