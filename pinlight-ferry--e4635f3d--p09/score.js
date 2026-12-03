/* Three original plates, drawn as pressure on the bed. Nothing here is composited over the shadows. */
const Score=(()=>{
  const W=Optics.W,H=Optics.H, source=document.createElement('canvas');
  source.width=W;source.height=H;
  const g=source.getContext('2d',{willReadFrequently:true});
  const D=36,legacy='last-ferry-36s-v1',current='last-ferry-36s-v2';
  const mix=(a,b,u)=>a+(b-a)*u;
  function ease(t,a,b){const u=Math.max(0,Math.min(1,(t-a)/(b-a)));return u*u*(3-2*u);}
  // The pin at each foot stays at these exact bed coordinates across the change of scene.
  const feet=[[7,58,19,4,12],[23,57,16,3,11],[37,56,14,3,10],[49,55,11,2,9],[59,54,9,2,8]];
  const ranks=[0,8,2,10,12,4,14,6,3,11,1,9,15,7,13,5];
  const acts=[
    {title:'候潮',english:'The berth',line:'栅门尚未合上，最后一盏灯守着跳板。'},
    {title:'离岸',english:'The crossing',line:'汽笛落下。船腹掠过暗流，岸上的人已看不见了。'},
    {title:'余光',english:'First light',line:'晨光穿过空桩。昨夜的栅栏，在水上又立了一遍。'}
  ];
  const ink=n=>'rgb('+[n,n,n].join(',')+')';
  function rect(x,y,w,h,n){g.fillStyle=ink(n);g.fillRect(x,y,w,h);}
  function path(points,n,fill=true,width=1){
    g.beginPath();g.moveTo(...points[0]);for(const p of points.slice(1))g.lineTo(...p);
    if(fill){g.closePath();g.fillStyle=ink(n);g.fill();}
    else{g.lineWidth=width;g.strokeStyle=ink(n);g.stroke();}
  }
  function oval(x,y,rx,ry,n){
    g.fillStyle=ink(n);g.beginPath();g.ellipse(x,y,rx,ry,0,0,Math.PI*2);g.fill();
  }
  function sea(t,horizon,sun,act,skyTop=act===1?75:61) {
    rect(0,0,W,H,0);
    // Soft air is broken into halftone on the pin bed.
    const sky=g.createLinearGradient(0,0,0,horizon);
    sky.addColorStop(0,ink(skyTop));sky.addColorStop(.70,ink(14));sky.addColorStop(1,ink(6));
    g.fillStyle=sky;g.fillRect(0,0,W,horizon);
    // The narrow drifting bands leave a broad quiet opening around the moon.
    for(let j=0;j<9;j++){
      const x=(Optics.grain(j+416)*151+t*.12)%151-8;
      oval(x,3+Optics.grain(j+570)*18,7+Optics.grain(j+71)*10,.5+Optics.grain(j+211)*.8,24+j*2);
    }
    oval(sun[0],sun[1],sun[2],sun[2],0);
    const shore=[[0,horizon+1]];
    for(let x=0;x<133;x+=3)shore.push([x,horizon-2-2*Math.sin(x*.10+act)-1.6*Math.sin(x*.043+act)-Optics.grain(x)*2]);
    shore.push([132,horizon+1]);path(shore,71);
    rect(0,horizon,W,H-horizon,7);
    for(let j=0;j<135;j++){
      const seed=Optics.grain(j*7+4), dep=Optics.grain(j*3+77);
      const y=horizon+.6+(H-horizon)*dep;
      const x=((seed*151+t*(.1+.35*dep))%151)-12;
      const length=1+dep*6+Optics.grain(j+9)*4;
      const shine=Math.abs(x-sun[0])<(y-horizon)*.30+4;
      path([[x,y],[x+length*.48,y-.15],[x+length,y+.12]],shine?0:48+80*dep,false,dep*.75+.5);
    }
  }
  function gull(x,y,size){path([[x-size,y-.6*size],[x-.4*size,y-.45*size],[x,y],[x+.45*size,y-.73*size],[x+size*1.2,y-.92*size]],180,false,.65);}
  function boat(x,y,s,t) {
    g.save();g.translate(x,y);g.scale(s,s);
    // Hull, bright gunwale, wheelhouse windows, mast and two stepped passenger decks.
    path([[-29,-3],[-20,-2],[13,-2],[28,-6],[22,1],[13,4],[-18,4],[-25,1]],237);
    path([[-25,-3],[-7,-2],[13,-3],[27,-6]],90,false,.85);
    rect(-21,-9,32,6,163);rect(-23,-10,36,1.25,235);
    for(let i=0;i<7;i++)rect(-19+i*4.1,-8,2.7,3,2);
    rect(3,-15,11,8,208);rect(2,-16,13,1.3,247);
    rect(4.4,-13.8,3,3.1,0);rect(9,-13.8,3,3.1,0);
    rect(-9,-17,3.6,7,218);rect(-9.4,-17.8,4.3,1.3,246);
    path([[.5,-10],[.5,-25]],218,false,.95);
    path([[.5,-24],[-14,-10]],115,false,.45);
    path([[.5,-24],[18,-5]],135,false,.48);
    path([[.5,-24],[5,-23],[.5,-21.8]],196);
    for(let i=0;i<6;i++)rect(-21+i*3,-12,.5,1.8,162);
    path([[-22,-12],[0,-12]],154,false,.52);
    for(let i=0;i<4;i++) {
      const drift=Math.sin(t*.5+i)*.4;
      oval(-12-i*3.4,-19-i*1.12+drift,2.4+i*.7,1.05+i*.27,98-i*16);
    }
    g.restore();
  }
  function quay(t,amount) {
    g.save();g.translate(amount,0);
    // Timber ferry shelter and boarded gangway in the foreground.
    path([[-4,51],[22,51],[43,56],[40,59],[-4,56]],223);
    for(const [x,y] of [[1,56],[14,57],[34,58]]) {
      path([[x,y],[x+2.2,y],[x+1.5,75],[x-.4,75]],205);
      path([[x,61],[x+10,57]],140,false,1.0);
    }
    rect(1,33,1.5,19,234);rect(18,32,1.7,20,234);
    path([[-4,33],[7,24],[11,24],[24,32],[23,34]],231);
    path([[0,35],[18,35]],109,false,.7);
    rect(4,44,8,1,208);rect(4,45,1,4,200);rect(11,45,1,4,200);
    for(let i=0;i<6;i++){const x=23+i*3; rect(x,48+i*.62,.85,6.4,221);}
    path([[21,48],[40,52]],205,false,.8);
    g.restore();
  }
  function turning(t) {
    const pan=ease(t,18,28),dawn=ease(t,25,36);
    const sun=[mix(23,83,pan),mix(19,33,pan)-13*dawn,mix(6.5,10.5,pan)];
    sea(t,mix(43,45,pan),sun,1+pan,mix(75,61,pan));
    const x=mix(46+(t-12)*37/12,96,pan)+8*dawn;
    const y=mix(53+.55*Math.sin(t),44.5,pan);
    const size=mix(1.63,.53,pan)-.16*dawn;
    g.save();g.globalAlpha=1-pan;
    for(let j=0;j<5;j++)path([[x-32,y+4],[x-42-j*3,y+5+j],[x-66,y+4+j*2]],102-j*11,false,.85);
    g.restore();boat(x,y,size,t);
    gull(mix(91-(t-12)*13/12,35,pan),mix(13+(t-12)/6,18,pan),mix(3.3,2,pan));
    gull(mix(99-(t-12)*16/12,42,pan),mix(11,16,pan),mix(2.1,1.4,pan));
    const lift=ease(t,18,20.6), sink=ease(t,22,27.1);
    const posts=feet.map(([x,y,len,width])=>({x,y,width,top:y-len*(1-sink)*lift}));
    // Rail and slats subside into the same dark feet. The image below them is cast by
    // the light in optics.js; this score draws no reflected post on the water.
    g.save();g.globalAlpha=lift;
    for(const {x,y,width,top} of posts){
      path([[x-width/2,top+1],[x,top],[x+width/2,top+1],[x+width/2,y],[x-width/2,y]],224);
      rect(x-width/2+.2,top+1,.55,Math.max(0,y-top-1),100);
    }
    g.globalAlpha=lift*(1-sink);
    path(posts.map(p=>[p.x,p.top+2]),219,false,1.35);
    path(posts.map(p=>[p.x,mix(p.top,p.y,.57)]),158,false,.8);
    g.restore();
  }
  function image(t,edition=current) {
    const a=Math.min(2,Math.floor(t/12)),u=(t-12*a)/12;
    const revised=edition===current&&t>=18;
    if(revised){turning(t);}
    else if(a===0){
      sea(t,44,[76,17+u*3,9.5],0);
      boat(75+u*12,52+.45*Math.sin(t*.8),.98,t);
      quay(t,-u*1.7);
      gull(49+u*3,19-u,2);gull(54+u*5,17-u,1.35);
      path([[123,70],[125,69],[125,80],[122,80]],198);
    } else if(a===1){
      sea(t,43,[23,19,6.5],1);
      const x=46+u*37, y=53+.55*Math.sin(t);
      for(let j=0;j<5;j++)path([[x-32,y+4],[x-42-j*3,y+5+j],[x-66,y+4+j*2]],102-j*11,false,.85);
      boat(x,y,1.63,t);
      gull(91-u*13,13+u*2,3.3);gull(99-u*16,11,2.1);
    } else {
      const sun=[83,36-u*15,10.5];
      sea(t,45,sun,2);
      boat(95+u*11,45,.33-u*.12,t);
      // The high cut ends of the posts throw distinct shadows across the creek at dawn.
      const posts=[[4,46,5.8,25],[23,48,4.5,19],[40,49,3.5,15],[52,49.5,2.6,12],[61,50,2.1,9]];
      for(const [x,y,w,l] of posts) {
        path([[x,y+1],[x+w*.38,y],[x+w,y+1],[x+w*.76,y+l],[x+.4,y+l]],228);
        rect(x+w*.25,y+2,.75,l-2,130);
      }
      path([[6,49],[14,54],[24,51],[32,56],[41,52],[47,55],[53,52]],183,false,.72);
      gull(31+u*10,21-u*4,2.1);gull(35+u*13,18-u*3,1.4);
    }
    const rgba=g.getImageData(0,0,W,H).data, bed=new Uint8Array(W*H);
    for(let i=0;i<bed.length;i++) {
      const pressure=rgba[i*4]/255,x=i%W,y=Math.floor(i/W);
      const rank=(ranks[(x%4)+4*(y%4)]+Optics.grain(i)) / 16;
      const density=Math.min(1,pressure*1.48);
      if(rank<density)bed[i]=Math.max(1,Math.round(pressure*(4+rank*5)));
    }
    if(revised){
      // The far bank and receding boat are pressed shallow as the near feet catch low light.
      const retreat=ease(t,22,27.6);
      for(let y=0;y<53;y++){
        const shallow=retreat*(1-ease(y,47,53));
        for(let x=0;x<W;x++){
          const i=y*W+x;
          bed[i]-=Math.round(shallow*Math.max(0,bed[i]-2));
        }
      }
      for(const [x,y,,width,level] of feet){
        const height=Math.round(level*ease(t,18,20.6));
        for(let dx=-Math.floor(width/2);dx<=Math.floor(width/2);dx++)
          bed[y*W+x+dx]=Math.max(bed[y*W+x+dx],height);
      }
    }
    return bed;
  }
  // Azimuth measured anticlockwise from screen east; sunlight moves independently of the vessel.
  function lamp(t,edition=current){
    if(edition===current&&t>=18){
      // At the feet, the lamp makes a half-turn. A 12-level ridge can throw a 14-cell
      // shadow across the same stretch of water. More morning light shortens it again.
      const toRail=ease(t,18,21.5),toWater=ease(t,21.5,27.6),rise=ease(t,29,36);
      return {az:Math.round(mix(mix(135,269,toRail),89,toWater)-11*rise),
        el:Math.round(mix(mix(32,29,toRail),18,toWater)+6*rise)};
    }
    if(t<12)return {az:Math.round(132+t*2),el:Math.round(34-t*.55)};
    if(t<24)return {az:Math.round(156-(t-12)*3.5),el:Math.round(28+(t-12)*.6)};
    return {az:Math.round(114-(t-24)*6.5),el:Math.round(35-(t-24)*1.4)};
  }
  return {D,acts,image,lamp,current,legacy};
})();
