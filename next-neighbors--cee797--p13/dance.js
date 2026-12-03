/* Stage coordinates: x east, y toward the foot. Dancers a/b keep their identities. */
(function (root) {
  "use strict";
  const score = [
    ["A1", 0, 8, "邻居绕背", "看同列的邻居，右肩迎过，背靠背侧移，倒步回原位。全程面朝原方向。", "邻居，绕背一周"],
    ["A1", 8, 8, "邻居右手转", "邻居伸右手，沿小圆走满一圈。松手，转向四人中心。", "右手，转一周"],
    ["A2", 16, 8, "四人左圆", "四人牵手面向中心，向各自左手走一整圈，回到原角。", "四人牵，左圆一周"],
    ["A2", 24, 8, "小列进退", "松开舞伴的手，同列邻居仍牵手。面向舞伴，小步进四拍、退四拍。", "两列，进四退四"],
    ["B1", 32, 8, "右手星", "四人右手轻触中心，顺时针走一圈，回原角。", "搭右手，一圈星"],
    ["B1", 40, 8, "左手星", "原地换左手，反方向走一圈。末拍向内，准备牵圈。", "换左手，星回来"],
    ["B2", 48, 8, "四人左圆", "同一组再牵成圈，向左走满一圈，回到自己的列。", "四人牵，左圆一周"],
    ["B2", 56, 4, "向心进退", "面向圈心，小步进二拍、退二拍。松手，转向同列旧邻。", "向心进，向外退"],
    ["B2", 60, 4, "穿过换邻", "同列旧邻右肩相过，与舞伴并排前进一排。眼前有邻就接下一轮，无邻就在端点候一轮。", "松手，穿过换邻"]
  ].map(([phrase, start, len, name, how, cue]) => ({phrase,start,len,name,how,cue}));
  const initial = n => Array.from({length:n},(_,id)=>({id,dir:id%2 ? -1:1}));
  function groups(rows) {
    const active=[], waiting=[];
    for (let i=0;i<rows.length;i++) {
      if(rows[i].dir===1 && rows[i+1]?.dir===-1) { active.push([i,i+1]); i++; }
      else waiting.push(i);
    }
    return {active,waiting};
  }
  function advance(rows) {
    const next=rows.slice();
    const {active,waiting}=groups(rows);
    for(const [i,j] of active) [next[i],next[j]]=[rows[j],rows[i]];
    for(const i of waiting) next[i]={id:rows[i].id,dir:-rows[i].dir};
    return next;
  }
  function rounds(n){
    if(!Number.isInteger(n)||n<3||n>12) throw RangeError("需要 3 至 12 对");
    const all=[initial(n)];
    for(let i=0;i<2*n;i++) all.push(advance(all.at(-1)));
    return all;
  }
  function turn(x,y,cx,cy,a) {
    const c=Math.cos(a),s=Math.sin(a);
    return [cx+(x-cx)*c-(y-cy)*s,cy+(x-cx)*s+(y-cy)*c];
  }
  function figure(t){return score.find(f=>t<f.start+f.len)||score.at(-1)}
  // t is elapsed beats [0,64]. Facing arrows describe the direction of the nose.
  function pose(rows,t) {
    const {waiting}=groups(rows), f=figure(t), u=(t-f.start)/f.len, half=2*Math.PI*u;
    return rows.flatMap(({id,dir},row)=>[0,1].map(role=>{
      const x0=(role===0?-.5:.5)*dir, y0=row, cy=row+dir*.5;
      let x=x0,y=y0,dx=0,dy=dir;
      if(waiting.includes(row)){
        if(t>=48) {
          const a=Math.PI*Math.min(1,(t-48)/8);
          x=x0*Math.cos(a); y=y0+.48*x0*Math.sin(a);
          if(t>=56) dy=-dir;
          else {dx=-Math.sign(x0)*Math.sin(a);dy=dir*Math.cos(a)}
        }
      } else if(f.start<=8) {
        // Slightly elliptical to retain clearance between the two file lanes.
        const [rx,ry]=turn(0,y0,0,cy,half);
        x=x0+.51*rx; y=ry;
        if(f.start===8){dx=-(ry-cy);dy=rx}
      } else if([16,32,40,48].includes(f.start)) {
        const sign=f.start===40?-1:1;
        [x,y]=turn(x0,y0,0,cy,sign*half);
        if(f.start===16 || f.start===48){dx=-x;dy=cy-y}
        else {dx=-(y-cy)*sign;dy=x*sign}
      } else if(f.start===24) {
        x=x0*(1-.72*Math.sin(Math.PI*u)); dx=-x0;dy=0;
      } else if(f.start===56){
        const k=1-.22*Math.sin(Math.PI*u);
        x=x0*k;y=cy+(y0-cy)*k;dx=-x;dy=cy-y;
      } else {
        x=x0+.12*dir*Math.sin(Math.PI*u); y=y0+dir*u;
      }
      return {id,role,x,y,heading:Math.atan2(dx,-dy)*180/Math.PI,wait:waiting.includes(row)};
    }));
  }
  function returns(rows,next) {
    return groups(rows).waiting.map(i=>{
      const head=i===0, inward=head?1:-1;
      return {id:rows[i].id, side:head?"队首":"队尾", facing:head?"队尾":"队首",
        neighbor:next[i+inward].id, left:inward===1?"甲":"乙",right:inward===1?"乙":"甲"};
    });
  }
  function waitingCue(t){
    if(t<48) return "留在端排，保持原侧，等到第 49 拍。";
    if(t<56) return "交换左右，用八拍绕过舞伴，转身向队内。";
    if(t<60) return "换边已到位，留在端排，面朝队内。";
    return "看同列来人，等本轮走完，再用右肩接绕背。";
  }
  function endDrill(all,id,side) {
    const cycle=all.length-1, edge=side==="队首"?0:all[0].length-1;
    const wait=all.slice(0,cycle).findIndex(rows=>rows[edge].id===id && groups(rows).waiting.includes(edge));
    if(wait===-1) throw RangeError("未找到该对的候场轮");
    const event=returns(all[wait],all[wait+1]).find(e=>e.id===id);
    const steps=[];
    if(wait>0) steps.push({r:wait-1,t:60,task:"穿过旧邻，走到"+side+"，在端排收步。"});
    steps.push({r:wait,t:0,task:"保持原侧，整轮留在"+side+"。"},
      {r:wait,t:48,task:"开始与舞伴换边，八拍走完半圈。"},
      {r:wait,t:56,task:"检查落位：图顶为队首，左列"+event.left+"、右列"+event.right+"，两人朝"+event.facing+"。"},
      {r:wait,t:60,task:"抬眼找同列来人。留在端排，准备接右肩。"},
      {r:(wait+1)%cycle,t:0,repeat:wait===cycle-1,task:"与新邻右肩绕背，从"+side+"回到四人组。"});
    return {id,side,wait,event,steps};
  }
  const api={score,groups,advance,rounds,pose,figure,returns,waitingCue,endDrill};
  if(typeof module!=="undefined") module.exports=api; else root.Dance=api;
})(globalThis);
