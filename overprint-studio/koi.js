/* A three-block koi woodcut. Plate coordinates are shared with the print bed. */
(() => {
  'use strict';

  const TAU = Math.PI * 2;
  const clamp = (n,lo,hi) => Math.max(lo,Math.min(n,hi));
  const lerp = (a,b,t) => a+(b-a)*t;
  const pair = (a,b,t) => [lerp(a[0],b[0],t),lerp(a[1],b[1],t)];

  function random(x,y,z) {
    let n = Math.imul(x+1,374761393) + Math.imul(y+1,668265263) + Math.imul(z+1,1619);
    n = Math.imul(n ^ n >>> 13,1274126177);
    return ((n ^ n >>> 16)>>>0)/4294967296;
  }

  // Interpolate through a cut edge, preserving every drafted point.
  function curve(points,t) {
    const max = points.length-1, position = clamp(t,0,1)*max;
    const i = Math.min(max-1,Math.floor(position)), f = position-i, f2=f*f, f3=f2*f;
    const a=points[Math.max(0,i-1)], b=points[i], c=points[i+1], d=points[Math.min(max,i+2)];
    return [0,1].map(k => .5*((2*b[k])+(-a[k]+c[k])*f+
      (2*a[k]-5*b[k]+4*c[k]-d[k])*f2+(-a[k]+3*b[k]-3*c[k]+d[k])*f3));
  }

  function smooth(points,closed=false) {
    const p = new Path2D(), n=points.length;
    p.moveTo(...points[0]);
    for (let i=0;i<(closed?n:n-1);i++) {
      const a=points[closed?(i-1+n)%n:Math.max(0,i-1)], b=points[i];
      const c=points[(i+1)%n], d=points[closed?(i+2)%n:Math.min(n-1,i+2)];
      p.bezierCurveTo(b[0]+(c[0]-a[0])/6,b[1]+(c[1]-a[1])/6,
        c[0]-(d[0]-b[0])/6,c[1]-(d[1]-b[1])/6,...c);
    }
    if (closed) p.closePath();
    return p;
  }

  function stroke(ctx,pts,width=1) {
    ctx.lineWidth=width;
    ctx.stroke(smooth(pts));
  }

  function inkOut(ctx,shape,rim=0) {
    ctx.save(); ctx.globalCompositeOperation='destination-out';
    ctx.fill(shape);
    if (rim) { ctx.lineWidth=rim; ctx.stroke(shape); }
    ctx.restore();
  }

  // First tancho has a long turned shoulder. The second fish turns below its tail.
  const fishDrawings=[
    {spine:[[123,116],[155,119],[211,134],[267,169],[310,220],[332,277],[327,334],[337,380],[371,410]],
      mass:1.02, tailTwist:1,
      spots:[
        [[.01,-.42],[.037,-.77],[.09,-.85],[.133,-.56],[.143,-.12],[.16,.02],[.143,.43],[.112,.55],[.094,.77],[.05,.71],[.026,.42]],
        [[.184,-1.1],[.223,-.82],[.215,-.52],[.258,-.44],[.258,-.06],[.285,.13],[.254,.42],[.29,.57],[.277,.92],[.294,1.12],[.403,1.16],[.413,.85],[.45,.61],[.43,.33],[.46,.12],[.42,-.05],[.446,-.39],[.422,-.64],[.396,-.55],[.365,-.78],[.355,-1.08]],
        [[.489,-1.08],[.494,-.71],[.532,-.58],[.514,-.30],[.538,-.07],[.59,-.13],[.61,.17],[.658,.26],[.686,.02],[.677,-.24],[.725,-.32],[.755,-.68],[.733,-1.14]],
        [[.736,.98],[.748,.48],[.792,.25],[.784,-.03],[.829,-.27],[.859,-.11],[.885,-.43],[.948,-.42],[.96,.08],[.913,.41],[.925,.89],[.894,1.12]],
        [[.477,.70],[.488,.57],[.505,.60],[.514,.81],[.495,.95],[.482,.89]]
      ]},
    {spine:[[470,518],[436,534],[389,530],[330,507],[278,467],[236,415],[209,354],[177,310],[141,289]],
      mass:1.05, tailTwist:-1,
      spots:[
        [[.017,-.62],[.056,-.97],[.108,-1.12],[.143,-.80],[.124,-.55],[.157,-.43],[.138,-.17],[.10,-.28],[.072,-.05],[.039,-.18]],
        [[.194,-.91],[.235,-1.1],[.341,-1.13],[.36,-.74],[.409,-.61],[.419,-.27],[.4,-.13],[.428,.18],[.398,.52],[.412,.74],[.379,.99],[.316,.89],[.314,.59],[.289,.47],[.3,.15],[.26,.05],[.25,-.27],[.215,-.35]],
        [[.459,.99],[.463,.64],[.492,.49],[.481,.20],[.521,.11],[.543,-.11],[.584,-.19],[.594,-.48],[.643,-.57],[.655,-.27],[.69,-.10],[.675,.24],[.699,.49],[.663,.85],[.681,1.14]],
        [[.737,-1.1],[.757,-.66],[.784,-.75],[.799,-.34],[.835,-.43],[.842,-.12],[.899,.02],[.918,-.16],[.954,-.30],[.98,-.72],[.981,-1.1]],
        [[.70,.10],[.713,-.08],[.738,-.09],[.742,.14],[.722,.24]],
        [[.15,.46],[.165,.32],[.185,.4],[.184,.59],[.164,.66]]
      ]}
  ];

  const widths = [[0,0],[.009,12],[.028,22],[.065,29],[.12,35],[.20,40],
    [.31,46],[.41,47],[.53,43],[.65,35],[.77,25],[.88,15],[.96,8.5],[1,6.7]];

  function halfWidth(t) {
    for (let i=1;i<widths.length;i++) {
      const [bt,bw]=widths[i];
      if (t<=bt) {
        const [at,aw]=widths[i-1];
        return lerp(aw,bw,(t-at)/(bt-at));
      }
    }
    return widths.at(-1)[1];
  }

  function anatomy(spec) {
    function frame(t) {
      const p=curve(spec.spine,t), l=curve(spec.spine,t-.001), r=curve(spec.spine,t+.001);
      const dx=r[0]-l[0], dy=r[1]-l[1], len=Math.hypot(dx,dy) || 1;
      return {x:p[0],y:p[1],dx:dx/len,dy:dy/len,nx:-dy/len,ny:dx/len};
    }
    function at(t,v=0) {
      t=clamp(t,0,1);
      const a=frame(t), w=halfWidth(t)*spec.mass;
      return [a.x+a.nx*w*v,a.y+a.ny*w*v];
    }
    function world(frame,along,normal) {
      return [frame.x+frame.dx*along+frame.nx*normal,frame.y+frame.dy*along+frame.ny*normal];
    }
    const edge=[];
    for (let i=0;i<=110;i++) edge.push(at(i/110,-1));
    for (let i=110;i>0;i--) edge.push(at(i/110,1));
    const body=smooth(edge,true);
    return {at,frame,world,body};
  }

  function decal(fish,coords,seed,id) {
    return smooth(coords.map(([t,v],i) => fish.at(t+(random(i,id,seed)-.5)*.014,
      v+(random(id,i+7,seed)-.5)*.07)),true);
  }

  function drawFin(ctx,plate,fish,spec,attach,sign,factor,kind) {
    const f=fish.frame(attach), w=halfWidth(attach)*spec.mass;
    const p=(x,y)=>fish.world(f,x*factor,(w+y*factor)*sign);
    const fan = [[-19,-9],[-13,3],[-8,17],[4,36],[18,51],[35,57],
      [43,56],[47,51],[49,45],[45,33],[41,21],[37,8],[40,-7]];
    const shape=smooth(fan.map(a=>p(...a)),true);
    inkOut(ctx,shape,4.0);
    if (plate===0) {
      ctx.fill(shape);
      const light=smooth([p(-7,8),p(9,31),p(25,47),p(40,54),p(30,46),p(9,28)],true);
      inkOut(ctx,light);
    } else if (plate===1 && kind==='pectoral') {
      ctx.fill(smooth([p(-13,-5),p(-7,8),p(-2,11),p(4,12),p(12,22),p(15,14),p(20,13),p(22,6),p(30,6),p(30,-6)],true));
    } else if (plate===2) {
      ctx.lineWidth=1.35; ctx.stroke(shape);
      for(let i=0;i<12;i++) {
        const a=i/11;
        const end = curve(fan.slice(4,13),a);
        const sx=lerp(-15,23,a), sy=lerp(-4,-3,a);
        const dx=end[0]-sx, dy=end[1]-sy;
        stroke(ctx,[p(sx,sy),p(sx+dx*.39-2,sy+dy*.44),p(sx+dx*.76-1,sy+dy*.80),p(end[0]-1,end[1]-1)],i===0?1.5:.84);
        if (i%2===0) stroke(ctx,[p(sx+dx*.44,sy+dy*.50),p(sx+dx*.75+1,sy+dy*.78),p(end[0]+1,end[1]-2)],.55);
      }
      ctx.fill(smooth([p(-17,-7),p(-7,1),p(5,9),p(3,6),p(16,9),p(16,5),p(26,6),p(35,-4)],true));
    }
  }

  function drawTail(ctx,plate,fish,spec,id) {
    const f=fish.frame(1), flip=spec.tailTwist;
    const p=(x,y)=>fish.world(f,x,y*flip);
    const outer=[[-8,-7],[4,-8],[16,-15],[29,-28],[52,-37],[76,-37],[91,-43],
      [85,-30],[78,-17],[69,-6],[51,4],[46,8],[57,13],[70,21],[78,35],[90,50],
      [74,47],[59,43],[46,37],[29,25],[15,13],[0,7],[-8,7]];
    const outline=smooth(outer.map(a=>p(...a)),true);
    inkOut(ctx,outline,4);
    if (plate===0) {
      ctx.fill(outline);
      inkOut(ctx,smooth([p(9,-5),p(33,-17),p(58,-24),p(83,-37),p(60,-21),p(33,-13)],true));
    }
    if (plate===1) {
      ctx.fill(smooth([p(-7,-6),p(6,-8),p(20,-15),p(33,-16),p(28,-10),p(36,-7),
        p(22,-2),p(31,3),p(25,7),p(37,15),p(27,17),p(14,11),p(1,6),p(-7,6)],true));
      if(id===1) ctx.fill(smooth([p(46,36),p(57,37),p(73,44),p(77,47),p(62,43)],true));
    }
    if (plate===2) {
      ctx.lineWidth=1.7; ctx.stroke(outline);
      const tips=[[[91,-43],[85,-30],[78,-17],[69,-6],[53,3]],
        [[50,10],[63,16],[72,24],[80,38],[90,50]]];
      for(let j=0;j<2;j++) {
        for(let i=0;i<12;i++) {
          const a=i/11, end=curve(tips[j],a), sy=j ? lerp(0,5.5,a) : lerp(-6,0,a);
          const bend=j?-.8:-6*(1-a);
          stroke(ctx,[p(0,sy),p(17,sy+end[1]*.18+bend),p(end[0]*.57,end[1]*.66+bend),
            p(end[0]*.83,end[1]*.80+bend*.5),p(end[0]-1,end[1])],i%4===0?1.22:.72);
        }
      }
      stroke(ctx,[p(7,-6),p(22,-15),p(38,-28),p(66,-34)],1.9);
    }
  }

  function drawScales(ctx,fish,id,seed) {
    const {at}=fish;
    // Staggered rows lie against the turned flanks. The open sides face the head.
    const rows=28;
    for (let row=0;row<rows;row++) {
      const u=.232+row*.0245;
      const count=Math.max(4,Math.round(halfWidth(u)/5.4));
      const gap=2/count;
      for (let col=-1;col<count+1;col++) {
        const v=-1+(col+.50+(row%2)*.49)*gap;
        if (Math.abs(v)>1.05) continue;
        const r=random(row,col+2,seed+id*71);
        if (r<.13 || (r<.34 && Math.abs(v)<.34)) continue;
        const s=u+.017*Math.pow(Math.abs(v),1.5);
        const dv=gap*.48, ds=.020*(1-.30*Math.abs(v));
        const l=v-dv, right=v+dv;
        stroke(ctx,[at(s,l),at(s+ds*.70,v-dv*.67),at(s+ds,v),
          at(s+ds*.79,v+dv*.62),at(s+.0015,right)],r>.77||Math.abs(v)>.67 ? 1.05 : .74);
        if (r>.51 && (Math.abs(v)>.42 || row<7)) {
          stroke(ctx,[at(s+.003,v-dv*.88),at(s+ds*.55,v-dv*.48),at(s+ds*.65,v-dv*.08)],.52);
        }
      }
    }
    // Broken lateral line running under the scale courses.
    for (let i=0;i<21;i++) {
      const t=.245+i*.031;
      const v=.5+.07*Math.sin(i*.23);
      stroke(ctx,[at(t,v),at(t+.009,v+.016),at(t+.015,v+.008)],1.3);
    }
  }

  function head(ctx,fish,id) {
    const {at,frame,world}=fish;
    for (const sign of [-1,1]) {
      const side=(a,b)=>at(a,b*sign);
      // Operculum opens toward the pectoral fin.
      ctx.fill(smooth([side(.10,.91),side(.135,.88),side(.168,.75),side(.205,.62),
        side(.222,.31),side(.218,.14),side(.224,.24),side(.229,.40),side(.213,.69),
        side(.196,.89),side(.166,.96)],true));
      stroke(ctx,[side(.109,.80),side(.145,.76),side(.167,.64),side(.183,.53)],1.15);
      stroke(ctx,[side(.155,.43),side(.179,.47),side(.198,.38),side(.206,.27)],.84);
      // Short engraved incisions turn the cheek around its bony plate.
      for (let i=0;i<5;i++) {
        const u=.112+i*.013, v=.64-i*.031;
        stroke(ctx,[side(u,v),side(u+.007,v-.055),side(u+.010,v-.12)],.62+i*.045);
      }
      stroke(ctx,[side(.045,.44),side(.056,.48),side(.063,.58)],.76);
      stroke(ctx,[side(.02,.70),side(.041,.69),side(.049,.76)],.64);
      // Elliptical eye socket and a gouged paper glint.
      const eye=side(.073,.80), a=frame(.073);
      ctx.save(); ctx.translate(...eye); ctx.rotate(Math.atan2(a.dy,a.dx)+.23*sign);
      const socket = new Path2D(); socket.ellipse(0,0,6.3,3.7,0,0,TAU);
      inkOut(ctx,socket,1.5);
      ctx.lineWidth=1.4; ctx.stroke(socket);
      const pupil=new Path2D(); pupil.ellipse(-.8,.05,3.4,2.8,0,0,TAU); ctx.fill(pupil);
      const glint=new Path2D(); glint.arc(-1.64,-.82,.76,0,TAU); inkOut(ctx,glint);
      stroke(ctx,[[-7,-.6*sign],[-3,-4.25*sign],[1.6,-4.8*sign],[6.8,-2.1*sign]],1.2);
      ctx.restore();
      const nosePoint=side(.027,.46);
      const nostril=new Path2D(); nostril.ellipse(...nosePoint,1.4,1.0,0,0,TAU);ctx.fill(nostril);
      stroke(ctx,[side(.023,.25),side(.026,.35),side(.039,.45)],.85);
      // Barbels spring from the mouth corners and taper in cross section.
      const root=side(.027,.85), f=frame(.023);
      const w=(x,y)=>[root[0]+f.dx*x+f.nx*y*sign,root[1]+f.dy*x+f.ny*y*sign];
      const tilt=id?1:-1;
      ctx.fill(smooth([w(0,0),w(-7,3.6),w(-13,9.4),w(-21,12.5+tilt),
        w(-27,10.8+tilt),w(-30,8+tilt),w(-25,11.2+tilt),w(-19,11.7+tilt),
        w(-13,8.1),w(-6,2.1),w(.8,-1.15)],true));
      stroke(ctx,[side(.013,.72),side(.019,.91),side(.033,.97)],1.55);
    }
    const f=frame(.002), p=(x,y)=>world(f,x,y);
    ctx.fill(smooth([p(1.1,-9.4),p(-.5,-4),p(.4,0),p(-.5,4.2),p(1.1,9.4),
      p(-1.6,4.2),p(-1.7,-4.2)],true));
  }

  function dorsal(ctx,plate,fish) {
    const {at}=fish;
    const points=[[.31,-.05],[.341,-.20],[.375,-.29],[.40,-.26],[.427,-.29],
      [.453,-.26],[.489,-.30],[.525,-.25],[.557,-.28],[.594,-.25],[.623,-.27],
      [.652,-.22],[.69,-.24],[.741,-.17],[.717,-.06],[.618,.005],[.505,.018],[.4,.034],[.321,.025]];
    const fin=smooth(points.map(k=>at(...k)),true);
    if (plate===0) { inkOut(ctx,fin); ctx.fill(fin); }
    if (plate===1) inkOut(ctx,fin);
    if (plate===2) {
      inkOut(ctx,fin,1.5);
      ctx.lineWidth=1.05;ctx.stroke(fin);
      for(let i=0;i<24;i++) {
        const t=.334+i*.015;
        const height=Math.min((t-.31)*7,.25,(.754-t)*1.8);
        stroke(ctx,[at(t,.004),at(t+.011,-height*.45),at(t+.029,-height*.89)],i%4===0?1.18:.67);
      }
      stroke(ctx,[at(.326,.025),at(.408,.042),at(.513,.022),at(.627,-.003),at(.716,-.065)],1.8);
    }
  }

  const darkPatches=[
    [[[.361,-1.05],[.385,-.77],[.399,-.83],[.423,-.69],[.436,-.79],[.461,-.73],[.488,-.96],[.487,-1.13]],
      [[.598,.99],[.628,.81],[.648,.86],[.677,.70],[.705,.76],[.729,.68],[.748,.86],[.739,1.09]]],
    [[[.221,.96],[.246,.78],[.24,.57],[.266,.47],[.287,.51],[.292,.66],[.315,.67],[.332,.83],[.353,.79],[.363,1.08]],
      [[.523,-1.1],[.537,-.74],[.557,-.72],[.565,-.45],[.584,-.42],[.603,-.61],[.62,-.56],[.641,-.77],[.666,-.71],[.687,-1.1]],
      [[.808,.99],[.82,.64],[.834,.60],[.839,.38],[.857,.40],[.872,.28],[.89,.46],[.922,.52],[.937,.85],[.93,1.08]]]
  ];

  function paintFish(ctx,spec,plate,id,seed) {
    const fish=anatomy(spec), {at,body}=fish;
    drawTail(ctx,plate,fish,spec,id);
    for(const sign of [-1,1]) {
      drawFin(ctx,plate,fish,spec,.68,sign,.47,'pelvic');
      drawFin(ctx,plate,fish,spec,.258,sign,sign===spec.tailTwist?1.02:.92,'pectoral');
    }
    inkOut(ctx,body,3.2);
    ctx.save(); ctx.clip(body);
    if (plate===0) {
      if (id===0) {
        ctx.fill(body);
        // Paper flashes along the left cheek and shoulder.
        const flashes=[[[.018,.40],[.041,.22],[.074,.26],[.117,.08],[.164,.04],[.185,.2],[.164,.48],[.119,.62],[.086,.9],[.045,.86]],
          [[.229,-.91],[.273,-.76],[.342,-.8],[.43,-.92],[.487,-.79],[.547,-.83],[.613,-.98],[.662,-1.12],[.247,-1.14]]];
        flashes.forEach((points,i)=>inkOut(ctx,decal(fish,points,seed,20+i)));
      } else {
        ctx.fill(decal(fish,[[.005,-.89],[.066,-.78],[.126,-.56],[.194,-.59],[.254,-.43],
          [.359,-.59],[.458,-.35],[.557,-.41],[.682,-.1],[.81,-.08],[.92,.2],[1,.19],[1,-1.14],[.03,-1.15]],seed,22));
        ctx.fill(decal(fish,[[.13,.91],[.21,.74],[.33,.71],[.47,.9],[.62,.78],[.71,.91],[.8,1.1],[.13,1.12]],seed,23));
      }
    }
    if (plate===1) spec.spots.forEach((points,i)=>ctx.fill(decal(fish,points,seed,30+i)));
    if (plate===2) {
      drawScales(ctx,fish,id,seed);
      darkPatches[id].forEach((points,i)=>{
        const patch=decal(fish,points,seed,60+i);
        ctx.fill(patch);
        // A few reverse cuts carry the scales into the deep pigment on the flank.
        ctx.save(); ctx.clip(patch); ctx.globalCompositeOperation='destination-out';
        const sign=points[0][1]>0?1:-1;
        for (let k=0;k<8;k++) {
          const s=points[0][0]+.014+k*.017;
          const v=(.71+.12*(k%2))*sign;
          stroke(ctx,[at(s,v),at(s+.008,v+.048*sign),at(s+.014,v+.058*sign)],.72);
        }
        ctx.restore();
      });
      // Slender belly strokes turn into a dark edge near the foreshortened shoulder.
      for(const sign of [-1,1]) {
        for(let i=0;i<34;i++) {
          const t=.20+i*.021, r=random(i,id+31,seed);
          if (r<.23) continue;
          stroke(ctx,[at(t,sign*.967),at(t+.012,sign*(.88+r*.037)),at(t+.025,sign*(.858+r*.075))],r>.58?.98:.64);
        }
      }
    }
    dorsal(ctx,plate,fish);
    ctx.restore();
    if (plate===2) {
      ctx.lineWidth=1.72; ctx.stroke(body);
      ctx.fill(smooth([at(.057,.988),at(.128,.985),at(.254,.984),at(.397,.996),at(.494,.982),
        at(.456,.962),at(.364,.944),at(.277,.936),at(.193,.92),at(.124,.94)],true));
      head(ctx,fish,id);
    }
  }

  const currents=[
    {p:[[-40,27],[43,32],[111,18],[187,-6],[253,-23]],n:5,g:5,inks:[0,2]},
    {p:[[210,-24],[271,20],[345,40],[429,34],[527,9],[625,13]],n:9,g:5.3,inks:[0,2]},
    {p:[[368,-15],[382,21],[423,45],[484,56],[549,49],[611,28]],n:4,g:5,inks:[0]},
    {p:[[611,59],[558,76],[509,89],[477,113],[472,139],[495,153],[518,148],[531,133],[523,123],[508,129]],n:5,g:4.2,inks:[0,2]},
    {p:[[643,98],[578,104],[551,130],[540,161],[510,181],[473,178],[450,161]],n:4,g:5.2,inks:[0]},
    {p:[[-31,224],[28,202],[65,186],[87,161],[85,136],[69,127],[57,138],[65,148]],n:4,g:4.8,inks:[0,2]},
    {p:[[-45,365],[21,347],[68,349],[119,373],[149,414],[164,459],[153,494],[127,506],[102,497],[95,478],[103,464],[117,467]],n:5,g:4.5,inks:[0,2]},
    {p:[[-23,403],[32,386],[81,398],[114,428],[124,448]],n:4,g:4.5,inks:[0]},
    {p:[[635,223],[585,227],[553,249],[532,285],[522,335],[500,365],[471,375],[446,369]],n:6,g:4.5,inks:[0,2]},
    {p:[[623,351],[595,360],[574,382],[564,412],[576,441],[600,450],[627,444]],n:5,g:5.5,inks:[0]},
    {p:[[-37,585],[25,553],[80,543],[144,546],[210,571],[259,606],[307,629],[371,644],[447,637],[499,607]],n:6,g:5,inks:[0,2]},
    {p:[[-31,632],[15,603],[86,587],[138,596],[181,618],[212,656]],n:5,g:5.6,inks:[0]},
    {p:[[433,678],[494,650],[528,610],[555,565],[587,543],[620,541]],n:6,g:4.7,inks:[0,2]},
    {p:[[290,291],[262,296],[249,310],[250,328],[262,337],[280,331],[281,321],[273,319]],n:3,g:3.8,inks:[0]}
  ];

  function water(ctx,plate,seed) {
    if (plate===1) return;
    currents.forEach((c,id)=>{
      if (!c.inks.includes(plate)) return;
      for(let k=0;k<c.n;k++) {
        if (plate===2 ? (k!==1 && !(id%3===0 && k===c.n-1)) : k===1 && c.inks.includes(2)) continue;
        const pts=[], steps=Math.max(32,c.p.length*8);
        const start=random(k,id,seed)*.09, end=1-random(id,k+21,seed)*.12;
        for(let i=0;i<=steps;i++) {
          const t=lerp(start,end,i/steps), p=curve(c.p,t);
          const a=curve(c.p,t-.003), b=curve(c.p,t+.003);
          const dx=b[0]-a[0],dy=b[1]-a[1],len=Math.hypot(dx,dy)||1;
          const spacing=.33+.68*Math.sin(Math.PI*t)**.5;
          const off=(k-(c.n-1)*.5)*c.g*spacing+2.2*Math.sin(t*9+id+seed*.00007);
          pts.push([p[0]-dy/len*off,p[1]+dx/len*off]);
        }
        if(plate===2) {
          // Broken dark accents keep these long cuts behind the fish.
          const first=Math.floor(steps*(.11+random(k,id,222)*.16));
          stroke(ctx,pts.slice(first,Math.floor(steps*.64)),.88);
          if(id%2===0) stroke(ctx,pts.slice(Math.floor(steps*.73),steps),.70);
        } else stroke(ctx,pts,k%4===0?1.75:1.14);
      }
    });
  }

  window.KoiArtwork=function(ctx,plateIndex,seed=0) {
    if (plateIndex<0 || plateIndex>2) return;
    let s=Number(seed);
    if(!Number.isFinite(s)) s=Array.from(String(seed)).reduce((a,c)=>(a*31+c.charCodeAt(0))|0,0);
    s=s|0;
    ctx.save();
    ctx.strokeStyle='#000'; ctx.fillStyle='#000'; ctx.lineCap='round'; ctx.lineJoin='round';
    const bounds=new Path2D(); bounds.rect(0,0,600,650); ctx.clip(bounds);
    water(ctx,plateIndex,s);
    fishDrawings.forEach((spec,id)=>paintFish(ctx,spec,plateIndex,id,s));
    ctx.restore();
  };
})();
