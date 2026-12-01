// Original vector scenery. The projected front edge is the mechanical reference plane.
(function (root) {
  const ink='#233e40';
  const path=(d,fill,more='')=>`<path d="${d}" fill="${fill}" ${more}/>`;
  const line=(x,y,a,b,color=ink,w=1,more='')=>`<line x1="${x}" y1="${y}" x2="${a}" y2="${b}" stroke="${color}" stroke-width="${w}" ${more}/>`;
  const rect=(x,y,w,h,fill,more='')=>`<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="${fill}" ${more}/>`;
  const label=(x,y,s,color=ink,size=12,anchor='start')=>`<text x="${x}" y="${y}" fill="${color}" text-anchor="${anchor}" font-family="monospace" font-size="${size}" font-weight="bold">${s}</text>`;
  function beam(x,y,width,h,t,bias,scale,mini=false){
    const dx=mini?3:7, dy=mini?2:5;
    let art=path(`M${x} ${y}l${dx} -${dy}h${width}l-${dx} ${dy}Z`,t.light)+path(`M${x+width} ${y}l${dx} -${dy}v${h}l-${dx} ${dy}Z`,ink)+rect(x,y,width,h,t.color,`stroke="${ink}" stroke-width="1.6"`);
    const panels=Math.max(2,Math.round(width/(h*1.4))),cell=(width-8)/panels;
    for(let j=0;j<panels;j++){
      const a=x+4+cell*j;
      if(t.name==='Lattice'|| t.name==='Girder') art+=path(`M${a} ${y+h-3}L${a+cell/2} ${y+3}L${a+cell} ${y+h-3}Z`,t.name==='Lattice'?'#587e7e':'#a16834',`opacity=".76"`);
      else art+=line(a,y+2,a,y+h-2,ink,1,'opacity=".45"');
    }
    const b=x+width/2+bias*scale;
    art+=rect(b-h*.37,y-1,h*.74,h+2,ink);
    art+=line(b-2,y+h*.5,b+2,y+h*.5,'#f3d9a9',1.2);
    if(!mini) art+=line(x+2,y+h-2,x+width-2,y+h-2,ink,1,'opacity=".6"');
    return art;
  }
  function specimen(type){
    const t=Yard.types[type],w=t.w*1.03;
    return `<svg viewBox="0 0 53 22" aria-hidden="true">${beam((49-w)/2,8,w,9,t,-t.k,1,true)}</svg>`;
  }
  function harbour(w,h,site){
    const water=Math.round(h*.60), sx=w*.78, sy=water-69;
    let out=rect(0,0,w,h,'#ecdfbd')+rect(0,0,w,h,'url(#papergrain)');
    out+=`<circle cx="${sx}" cy="${sy}" r="${h*.125}" fill="#da8d66"/>`;
    let hills=`M0 ${water+4}`;
    for(let j=0;j<=64;j++){
      const x=w*j/64, y=water-16-13*Math.sin(j*.22+.3+site)-5*Math.sin(j*.55)-2*Math.sin(j*.9);
      hills+=` L${x.toFixed(1)} ${y.toFixed(1)}`;
    }
    out+=path(hills+`L${w} ${water+8}H0Z`,'#a9b39e');
    const bx=w*.88;
    out+=path(`M${w*.56} ${water} l30 -6 19 3 27 -4 20 2 21 -8 12 3 24 -4 16 5 20 -1 28 11 30 1 18 -5 24 2 15 8Z`,'#728d82');
    // Lighthouse and its keeper's hut, secondary landmarks at the far shore.
    out+=path(`M${bx-5} ${water-6}l2 -26h5l3 26Z`,'#526d66')+rect(bx-3,water-36,6,5,'#526d66')+path(`M${bx-5} ${water-36}l5 -5 5 5Z`,'#526d66')+rect(bx+8,water-12,17,9,'#7d8774')+path(`M${bx+5} ${water-12}l10 -7 13 7Z`,'#526d66');
    for(let j=0;j<3;j++){const x=w*.62+j*14, y=h*.21+Math.sin(j*2)*6;out+=path(`M${x} ${y}q3 -1 5 2q3 -4 7 -3`,'none','stroke="#7a7c67" stroke-width="1.5"');}
    out+=rect(0,water,w,h-water,'#a7bbb0')+rect(0,water,w,h-water,'url(#tide)');
    // Harbour tug, wheelhouse and reflection.
    const tx=w*.74,ty=water+19;
    out+=path(`M${tx} ${ty}h36l-6 5h-23Z`,'#6e8981')+rect(tx+9,ty-5,13,5,'#80968b')+rect(tx+13,ty-9,7,4,'#80968b')+line(tx+26,ty,tx+26,ty-12,'#728b82')+line(tx+4,ty+8,tx+34,ty+8,'#8ea99e',2);
    return out;
  }
  function render(scene,state,preview,phone,joint=null){
    const w=phone?565:880,h=phone?352:410;
    scene.setAttribute('viewBox',`0 0 ${w} ${h}`);
    const def=Yard.sites[state.site], blocks=state.blocks, ghost=preview?.block;
    const positions=[...blocks,...(ghost?[ghost]:[])];
    const lo=Math.min(-43,...positions.map(b=>b.x-b.w/2-7)),hi=Math.max(def.target+18,55,...positions.map(b=>b.x+b.w/2+5));
    const scale=(w*.88)/(hi-lo), zero=w*.04-lo*scale, px=x=>zero+x*scale;
    const base=h*.732, bh=Math.min(phone?19:24,(base-65)/(positions.length+1)),fy=i=>base-(i+1)*bh;
    const rows=preview?.rows || Yard.contacts(blocks),critical=preview?.critical||rows.reduce((a,b)=>a.margin<=b.margin?a:b);
    let draw=`<defs><pattern id="papergrain" width="7" height="8" patternUnits="userSpaceOnUse"><circle cx="1" cy="2" r=".7" fill="#847a5d" opacity=".14"/><circle cx="5" cy="6" r=".5" fill="#847a5d" opacity=".12"/></pattern><pattern id="tide" width="77" height="14" patternUnits="userSpaceOnUse"><path d="M2 9h16m22 -6h21m6 5h6" fill="none" stroke="#647f77" stroke-width="1" opacity=".48"/></pattern><pattern id="stone" width="38" height="20" patternUnits="userSpaceOnUse"><path d="M0 1h38M13 1v6m19 5v8" fill="none" stroke="#8a9990" opacity=".35"/></pattern></defs>`;
    draw+=harbour(w,h,state.site);
    const goal=px(def.target);
    draw+=line(goal,40,goal,h-35,'#aa532d',1.8,'stroke-dasharray="5 5"')+rect(goal-1,22,phone?89:102,23,'#914c30')+label(goal+6,38,`MARK ${def.target} cm`,'#fff5dc',phone?12:13);
    draw+=path(`M0 ${base}l8 -5h${zero}l-8 5Z`,'#8b9990')+rect(0,base,zero,h-base,'#415a58')+rect(0,base,zero,h-base,'url(#stone)')+rect(0,base,zero,7,'#203a3e')+line(zero,base,zero,h-20,ink,3);
    
    for(let i=0;i<blocks.length;i++){
      const b=blocks[i];
      const failing=state.status==='tipped'&&i>=rows.findIndex(c=>!c.stable), angle=failing?(rows.find(c=>!c.stable).center>rows.find(c=>!c.stable).right?5:-5):0;
      draw+=`<g class="settled" transform="rotate(${angle} ${px(b.x)} ${fy(i)+bh})">${beam(px(b.x-b.w/2),fy(i),b.w*scale,bh-1,Yard.types[b.type],b.bias,scale)}</g>`;
    }
    if(ghost){
      const top=fy(blocks.length)-25,mid=px(ghost.x), hook=top-23;
      draw+=line(mid,0,mid,hook,'#394d49',1.7)+path(`M${mid-3} ${hook-3}q-1 7 4 6q5 -1 3 -5`,'none',`stroke="${ink}" stroke-width="2.5"`);
      draw+=line(mid,hook,mid-ghost.w*scale*.28,top-3,'#49574c',1.5)+line(mid,hook,mid+ghost.w*scale*.28,top-3,'#49574c',1.5);
      draw+=rect(px(ghost.x-ghost.w/2),fy(blocks.length),ghost.w*scale,bh-1,preview.stable?'#72978733':'#c4674933',`stroke="${preview.stable?'#446956':'#ab432d'}" stroke-dasharray="5 4" stroke-width="1.7"`)+beam(px(ghost.x-ghost.w/2),top,ghost.w*scale,bh-1,Yard.types[ghost.type],ghost.bias,scale);
    }
    // The amber triangle sits exactly at the load center on the weakest joint.
    const selected=rows.find(r=>r.i===joint)||critical;
    const cx=px(selected.center),cy=base-selected.i*bh, left=px(selected.left),right=px(selected.right);
    const signal=selected.stable?'#31584e':'#a53523';
    const badge=selected.i?'J'+selected.i:'QUAY', tagWidth=selected.i?43:64;
    const labelX=Math.max(7,Math.min(left-22-tagWidth, zero-28-tagWidth));
    const by=cy+(selected.i===0?19:0), font=phone?18:14;
    if(left<right) draw+=line(left,cy,right,cy,signal,4);
    draw+=path(`M${labelX+tagWidth} ${by}H${left-10}L${left} ${cy}`,'none',`stroke="${signal}" stroke-width="1.8"`);
    draw+=rect(labelX,by-12,tagWidth,23,signal)+label(labelX+tagWidth/2,by+5,badge,'#fff5df',font,'middle');
    draw+=path(`M${cx} ${cy}l-5 8h10Z`,selected.stable?'#f9d77b':'#b13926',`stroke="${ink}" stroke-width="1"`);
    draw+=rect(0,h-29,w,29,'#d9d9c4')+line(0,h-29,w,h-29,ink);
    for(let n=Math.ceil(lo/2)*2;n<=hi;n+=2){const x=px(n);if(x<2||x>w-2)continue;draw+=line(x,h-29,x,h-(n%10===0?20:25),'#637469',1);if(n%10===0)draw+=label(x,h-6,String(n),'#354e47',phone?14:12,'middle');}
    draw+=label(w-6,h-7,'cm','#485c54',11,'end');
    scene.innerHTML=draw;
  }
  root.Harbour={ render,specimen };
})(globalThis);
