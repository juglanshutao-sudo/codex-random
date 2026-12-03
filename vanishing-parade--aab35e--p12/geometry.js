/* Physical geometry. Coordinates use one unit per 0.50 mm at full print size. */
(function (host) {
  "use strict";
  const pitch = 64;
  const ink = "#183b3b", paper = "#fff3d8", gold = "#edb561";
  const editions = {
    quay: {title:"渡口细雨", eng:"FERRY RAIN", modules:["C","H","B","K","S"], target:[-4,4], colors:["#ae4837","#be613e","#9a4136","#a75236","#ad4b40","#97503c"]},
    lantern: {title:"灯市夜雨", eng:"LANTERN RAIN", modules:["C","H","B","P","K","S"], target:[-8,8], colors:["#356261","#447775","#3a6866","#426e70","#2b6565","#3e7271","#466c69"]}
  };
  const height={C:24,H:13,B:15,P:6,K:15,S:9};
  const names={C:"伞冠",H:"帽檐与头巾",B:"前襟与握伞手",P:"披肩褶",K:"雨衣下摆",S:"靴与鞋底"};
  const labels="ABCDEFG";
  function piece(tag, coords, color, width, name) {
    return {tag,coords,color,width:width||0,name};
  }
  function strokes(key, side, i, kind, patch) {
    const E=editions[key], red=E.colors[i], pale=key==="quay"?"#e9a76b":"#c5d5aa", night=key==="lantern";
    const p=[], poly=(name,color,coords)=>p.push(piece("polygon",coords,color,0,name));
    const line=(name,color,width,coords)=>p.push(piece("polyline",coords,color,width,name));
    if(kind==="C"){
      poly("伞布",red,[[-4,0],[4,0],[8,4],[16,6],[24,11],[29,17],[25,17],[21,20],[15,17],[10,20],[4,18],[0,20],[-5,18],[-12,20],[-17,17],[-22,19],[-29,16],[-23,10],[-15,6],[-7,4]]);
      poly("伞面暗瓣",ink,[[0,2],[13,7],[21,13],[25,17],[21,20],[15,17],[12,11]]);
      poly("左侧透光瓣",pale,[[-2,2],[-15,8],[-22,15],[-17,17],[-12,15],[-9,9]]);
      line("冠脊",paper,.85,[[-25,14],[-15,8],[-3,3],[0,2],[12,7],[20,12]]);
      line("伞骨左",ink,.85,[[-1,3],[-7,10],[-12,18]]);
      line("伞骨右",paper,.8,[[1,3],[6,10],[10,18]]);
      poly("伞柄颈",ink,[[-3,18],[3,18],[3,24],[-3,24]]);
      poly("伞柄箍",ink,[[-3,21],[3,21],[9,23],[9,24],[-9,24],[-9,23]]);
      line("接缝骨",gold,1,[[0,18],[side==="U" && i===1 ? E.target[0] : -4,24]]);
      if(night) for(const x of [-18,-6,6,18]) poly("灯纹"+x,gold,[[x,12],[x+1,13.5],[x,15],[x-1,13.5]]);
    }else if(kind==="H"){
      const hood=side==="U" && i===2;
      poly("头巾",ink,[[-4,0],[4,0],[7,3],[8,7],[5,10],[4,13],[-4,13],[-5,10],[-8,8],[-8,4]]);
      poly("侧脸",hood?red:"#eabd88",hood?[[-5,5],[3,4],[7,6],[8,8],[5,9],[4,11],[-3,11]]:[[-3,3],[4,3],[5,5],[8,7],[5,8],[4,11],[0,12],[-4,9]]);
      poly("帽带",pale,[[-9,0],[7,0],[9,2],[4,3],[-6,3],[-10,2]]);
      if(hood) line("蓑帽边",pale,.8,[[-6,9],[1,10],[6,9]]);
      if(!hood) line("侧眼",ink,.9,[[3.1,5.4],[4.8,5.4]]);
      if(side==="U" && i===2) poly("巾脚绲边",ink,[[-4,10],[4,10],[9,12],[9,13],[-9,13],[-9,12]]);
      if(side==="L" && i===1){
        if(patch) line("补骨",gold,1.1,[[patch[0],0],[0,4],[patch[1],0]]);
      }else{
        line("围巾绣线",gold,1,[[0,9],[side==="U" && i===2 ? E.target[1] : 3,13]]);
      }
    }else if(kind==="B"){
      poly("短雨披",red,side==="U" && i===3?[[-4,0],[4,0],[8,5],[12,13],[8,15],[-8,15],[-12,13],[-8,5]]:[[-4,0],[4,0],[8,2],[12,8],[10,10],[6,9],[5,15],[-5,15],[-6,9],[-10,10],[-12,8],[-8,2]]);
      poly("披领",ink,[[-5,0],[5,0],[7,2],[0,6],[-7,2]]);
      line("伞杆",gold,1.15,[[-4,0],[-4,9]]);
      if(!(side==="U" && i===3)) poly("执柄手",pale,[[-7,6],[-5,5],[-3,6],[-2,8],[-5,10],[-7,9]]);
      if(side==="U" && i===3) line("披肩滚边",pale,1,[[-10,8],[-4,11],[3,11],[10,8]]);
      else line("手臂线",paper,.9,[[-8,4],[-9,7],[-6,9]]);
      line("衣缝",ink,.8,[[2,6],[2,15]]);
      if(i%2) poly("飘带",red,[[-7,2],[-13,5],[-17,4],[-13,8],[-6,5]]);
    }else if(kind==="K" || kind==="P"){
      const h=height[kind], w=kind==="K"?12:9;
      poly(names[kind],kind==="K"?ink:red,[[-5,0],[5,0],[w,h-3],[w-3,h-2],[6,h-1],[5,h],[-5,h],[-8,h-1],[-w,h-3]]);
      line("摆边",kind==="K"?pale:gold,.8,[[-w+2,h-4],[-5,h-2],[4,h-2],[w-2,h-4]]);
      line("褶线",kind==="K"?pale:ink,.75,[[1,2],[3,h-4]]);
      if(i%3===0) line("斜襟",pale,.72,[[-4,2],[-1,6],[-4,h-4]]);
    }else if(kind==="S"){
      poly("左靴",ink,side==="U"?[[-5,0],[-1,0],[-1,8],[-5,9],[-7,8],[-5,6]]:[[-5,0],[-1,0],[-2,6],[-5,8],[-10,8],[-10,6],[-6,5]]);
      poly("右靴",ink,side==="U"?[[1,0],[5,0],[5,6],[7,8],[6,9],[2,9]]:[[1,0],[5,0],[6,5],[10,7],[10,9],[4,9],[1,6]]);
      line("靴光",pale,.9,side==="U"?[[3,1],[4,6]]:[[3,1],[4,5],[7,7]]);
    }
    return p.map((s,k)=>({...s,id:side+labels[i]+"."+kind+"."+(k+1)}));
  }
  const sum=(xs)=>xs.reduce((a,b)=>a+b,0);
  function strip(key,side,patch) {
    const E=editions[key], n=E.modules.length+1;
    return Array.from({length:n},(_,i)=>{
      const kinds=side==="U"?E.modules.slice(0,i):E.modules.slice(i);
      let y=side==="U"?-sum(kinds.map(k=>height[k])):0;
      const marks=[];
      for(const k of kinds){
        for(const s of strokes(key,side,i,k,patch)){
          marks.push({...s,coords:s.coords.map(([a,b])=>[a+(i+.5)*pitch,b+y]),side,i,kind:k});
        }
        y+=height[k];
      }
      return marks;
    }).flat();
  }
  function assemble(key,phase,patch=editions[key].target) {
    const n=editions[key].modules.length+1, width=n*pitch;
    return ["U","L"].flatMap(side=>strip(key,side,patch).map(s=>{
      const dest=(s.i+(side==="U"?n-phase:0))%n;
      return {...s,dest,coords:s.coords.map(([x,y])=>[x+(dest-s.i)*pitch,y])};
    }));
  }
  function length(s){
    let d=0, pts=s.coords;
    for(let j=1;j<pts.length;j++)d+=Math.hypot(pts[j][0]-pts[j-1][0],pts[j][1]-pts[j-1][1]);
    if(s.tag==="polygon") d+=Math.hypot(pts[0][0]-pts.at(-1)[0],pts[0][1]-pts.at(-1)[1]);
    return d;
  }
  function mark(s,extra=""){
    const coords=s.coords.map(p=>p.join(",")).join(" ");
    const paint=s.tag==="polygon"?'fill="'+s.color+'"':'fill="none" stroke="'+s.color+'" stroke-width="'+s.width+'" stroke-linejoin="round" stroke-linecap="round"';
    return '<'+s.tag+' points="'+coords+'" '+paint+' data-mark="'+s.id+'" '+extra+'/>';
  }
  function joints(key,left,right) {
    const [a,b]=editions[key].target;
    return [left===a,right===b];
  }
  function occupants(key,phase) {
    const n=editions[key].modules.length+1;
    return Array.from({length:n},(_,j)=>{
      const upper=(j+phase)%n;
      return {j,upper,lower:j,kinds:[...editions[key].modules.slice(0,upper),...editions[key].modules.slice(j)],U:upper>0,L:j<n-1};
    });
  }
  host.Parade={editions,pitch,height,names,labels,strip,assemble,length,mark,joints,occupants};
})(typeof module==="object" && module.exports?module.exports:globalThis);
