export const WIDTH = 800, HEIGHT = 420, RADIUS = 11;
const EPS = 1e-7;
export const clamp = (n, low, high) => Math.max(low, Math.min(n, high));
export const reach = power => 160 + 12 * power;
const dot = (a,b) => a.x*b.x + a.y*b.y;
const advance = (point,dir,d) => ({x:point.x+dir.x*d,y:point.y+dir.y*d});
const difference = (a,b) => ({x:a.x-b.x,y:a.y-b.y});
const unit = a => {const n=Math.hypot(a.x,a.y); return {x:a.x/n,y:a.y/n};};

// Entry distance of the centre of a moving disc into an expanded circle.
// Starting strictly inside a sensor does not fire it again.
export function circleEntry(pos,dir,circle,radius){
  const offset=difference(pos,circle), along=dot(offset,dir), c=dot(offset,offset)-radius*radius;
  if(c < -EPS || along >= 0) return Infinity;
  const discriminant=along*along-c;
  if(discriminant < -EPS) return Infinity;
  const near=-along-Math.sqrt(Math.max(0,discriminant));
  return near >= -EPS ? Math.max(0,near) : Infinity;
}

function solidHits(level,pos,dir){
  const hits=[];
  const push=(d,normal,kind)=>{if(Number.isFinite(d)&&d>=-EPS&&dot(dir,normal)<-EPS) hits.push({d:Math.max(0,d),normal,kind});};
  if(dir.x<0) push((RADIUS-pos.x)/dir.x,{x:1,y:0},'rail');
  if(dir.x>0) push((WIDTH-RADIUS-pos.x)/dir.x,{x:-1,y:0},'rail');
  if(dir.y<0) push((RADIUS-pos.y)/dir.y,{x:0,y:1},'rail');
  if(dir.y>0) push((HEIGHT-RADIUS-pos.y)/dir.y,{x:0,y:-1},'rail');
  const cap=(center,r)=>{
    const d=circleEntry(pos,dir,center,r+RADIUS);
    if(Number.isFinite(d)) push(d,unit(difference(advance(pos,dir,d),center)),'bumper');
  };
  for(const post of level.posts||[]) cap(post,post.r);
  for(const bar of level.bars||[]){
    const tangent=unit(difference(bar.b,bar.a)), length=Math.hypot(bar.a.x-bar.b.x,bar.a.y-bar.b.y);
    cap(bar.a,bar.r); cap(bar.b,bar.r);
    for(const sign of [-1,1]){
      const n={x:-tangent.y*sign,y:tangent.x*sign}, approach=dot(dir,n);
      if(approach>=-EPS) continue;
      const d=(bar.r+RADIUS-dot(difference(pos,bar.a),n))/approach;
      const projected=dot(difference(advance(pos,dir,d),bar.a),tangent);
      if(projected>=-EPS&&projected<=length+EPS) push(d,n,'bumper');
    }
  }
  return hits;
}

export function trace(level,start,next,angle,power,distance=reach(power)){
  const radians=angle*Math.PI/180;
  let pos={...start}, dir={x:Math.cos(radians),y:-Math.sin(radians)}, walked=0, rails=0, result='rest';
  const points=[{...pos,d:0}], events=[];
  while(distance-walked>EPS){
    const hits=solidHits(level,pos,dir);
    const hitD=Math.min(...hits.map(h=>h.d));
    const limit=Math.min(distance-walked,hitD);
    let step=limit;
    const entries=[];
    for(const [i,t] of level.targets.entries()){
      const d=circleEntry(pos,dir,t,RADIUS+t.r);
      if(d<=limit+EPS) entries.push({d,i,kind:'target'});
    }
    for(const hole of level.holes||[]){
      const d=circleEntry(pos,dir,hole,RADIUS+hole.r);
      if(d<=limit+EPS) entries.push({d,kind:'hazard'});
    }
    entries.sort((a,b)=> Math.abs(a.d-b.d)>EPS ? a.d-b.d : (a.kind===b.kind ? (a.i??0)-(b.i??0) : a.kind==='hazard'?-1:1));
    for(const e of entries){
      if(e.kind==='hazard'){
        events.push({kind:'hazard',d:walked+e.d}); result='hazard'; step=e.d; break;
      }
      if(e.i<next) continue;
      const need=level.targets[e.i].bank||0;
      const kind=e.i!==next?'early':rails<need?'unbanked':'target';
      events.push({kind,i:e.i,d:walked+e.d});
      if(kind==='target' && ++next===level.targets.length){result='won';step=e.d;break;}
    }
    pos=advance(pos,dir,step); walked+=step;
    points.push({...pos,d:walked});
    if(result!=='rest'||hitD>limit+EPS||distance-walked<=EPS) break;
    const contact=hits.filter(h=>Math.abs(h.d-hitD)<EPS);
    // One simultaneous corner is one rail contact. Orthogonal faces flip
    // both components; tangent duplicates at capsule seams contribute once.
    const normals=[];
    for(const h of contact) if(!normals.some(n=>dot(n,h.normal)>1-EPS)) normals.push(h.normal);
    for(const n of normals){
      const approach=dot(dir,n);
      if(approach < 0) dir={x:dir.x-2*approach*n.x,y:dir.y-2*approach*n.y};
    }
    const kind=contact.some(h=>h.kind==='rail')?'rail':'bumper';
    if(kind==='rail') rails++;
    const event={kind,d:walked};
    if(kind==='rail'){
      event.sides=contact.filter(h=>h.kind==='rail').map(({normal:n})=>
        n.x>0?'左':n.x<0?'右':n.y>0?'上':'下');
    }
    events.push(event);
  }
  return {pos,next,result,points,events,distance:walked};
}

export function replay(level,shots){
  let pos={...level.start},next=0,result='rest';
  const turns=[];
  for(const {angle,power} of shots){
    if(result!=='rest'||turns.length>=level.strokes) throw Error('该局已经结束');
    if(!Number.isInteger(angle)||angle<0||angle>=360||!Number.isInteger(power)||power<1||power>100) throw Error('击球数据无效');
    const turn=trace(level,pos,next,angle,power);
    ({pos,next,result}=turn); turns.push(turn);
    if(result==='rest' && turns.length===level.strokes) result='exhausted';
  }
  return {pos,next,result,turns};
}

export function positionAt(turn,d){
  const end =turn.points.findIndex((p,i)=>i>0 && p.d>=d);
  if(end<0) return turn.pos;
  const a=turn.points[end-1], b=turn.points[end], k=clamp((d-a.d)/(b.d-a.d||1),0,1);
  return {x:a.x+(b.x-a.x)*k,y:a.y+(b.y-a.y)*k};
}
