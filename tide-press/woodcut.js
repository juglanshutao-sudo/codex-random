/* Tide Press. All measurements below are in the coordinates of the carved block. */
(() => {
  'use strict';

  const W = 1000, H = 600, TAU = Math.PI * 2;
  const palettes = {
    indigo: {paper:'#efdfb8', light:'#f6e9c9', cloud:'#c5b99c', sun:'#c75132', far:'#91a69a', mist:'#bdd0ba', mid:'#68958d', sea:'#34696c', dark:'#193e49', ink:'#102f3d', cut:'#a7c2ac'},
    moss:   {paper:'#e7dfbc', light:'#f4edce', cloud:'#bbba98', sun:'#c57c2f', far:'#9da988', mist:'#c4cba5', mid:'#899e74', sea:'#557b60', dark:'#304e43', ink:'#213e39', cut:'#c2cea1'},
    umber:  {paper:'#f0d5af', light:'#f9e7c6', cloud:'#cbb498', sun:'#a94232', far:'#c49c87', mist:'#dac2a2', mid:'#af8376', sea:'#8b5a53', dark:'#603d40', ink:'#412f38', cut:'#dfb29a'}
  };

  function random(seed) {
    return () => {
      seed |= 0;
      seed = seed + 0x6D2B79F5 | 0;
      let t = Math.imul(seed ^ seed >>> 15, 1 | seed);
      t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t;
      return ((t ^ t >>> 14) >>> 0) / 4294967296;
    };
  }

  function limit(v, a, b) { return Math.min(b, Math.max(a, v)); }
  function mix(a, b, t) { return a + (b - a) * t; }
  function point(x, y) { return {x, y}; }

  // The outer edge turns back beneath its own lip. A simple height field cannot
  // describe this overhang, so the master block is a chain of parametric cubics.
  const crest = [
    [-260,440], [-180,440,-100,442,-32,416], [64,390,115,335,173,257],
    [220,192,249,132,311,109], [361,89,413,94,451,125], [479,148,489,174,485,195],
    [473,171,453,159,432,162], [404,164,390,188,393,219], [398,295,499,372,592,409],
    [665,439,729,429,797,400], [893,358,959,372,1040,400], [1101,420,1164,393,1250,370], [1350,343,1454,414,1590,396]
  ];

  function sampleCrest(shape) {
    const samples = [];
    let [ax, ay] = shape[0], length = 0;
    const divisions = 22;
    for (const [bx, by, cx, cy, dx, dy] of shape.slice(1)) {
      for (let i = samples.length ? 1 : 0; i <= divisions; i++) {
        const v = i / divisions, u = 1 - v;
        const x = u**3 * ax + 3*u*u*v*bx + 3*u*v*v*cx + v**3 * dx;
        const y = u**3 * ay + 3*u*u*v*by + 3*u*v*v*cy + v**3 * dy;
        if (samples.length) {
          const prev = samples[samples.length - 1];
          length += Math.hypot(prev.x - x, prev.y - y);
        }
        samples.push({x, y, arc:length});
      }
      ax = dx; ay = dy;
    }
    return samples.map(p => ({...p, u:p.arc / length}));
  }
  const master = sampleCrest(crest);
  const flow = sampleCrest([
    ...crest.slice(0,4),
    [355,92,389,105,409,143],[431,183,424,231,458,281],
    [495,338,543,387,592,409],...crest.slice(9)
  ]);

  function polygon(ctx, pts, fill) {
    ctx.beginPath();
    ctx.moveTo(pts[0].x, pts[0].y);
    for (let i = 1; i < pts.length; i++) ctx.lineTo(pts[i].x, pts[i].y);
    ctx.closePath();
    ctx.fillStyle = fill;
    ctx.fill();
  }

  function sky(ctx, p, sx, sy, rand, storm) {
    ctx.fillStyle = p.paper;
    ctx.fillRect(0, 0, W, H);
    // Sparse drawn-out cloud banks and the little gaps left by a coarse roller.
    for (let j = 0; j < 19; j++) {
      const y = 32 + rand() * 284, x = rand() * W, w = 48 + rand() * 260;
      const sweep = 3 + rand() * 5;
      ctx.strokeStyle = p.cloud;
      ctx.globalAlpha = .34;
      ctx.lineWidth = .65;
      for (let k = 0; k < 2 + (j % 4); k++) {
        const dx = rand() * 26, py = y + k * (2.1 + rand());
        ctx.beginPath(); ctx.moveTo(x - w/2 + dx, py);
        ctx.bezierCurveTo(x - w*.21, py + sweep, x + w*.13, py - 2, x+w/2 - dx, py);
        ctx.stroke();
      }
    }
    ctx.globalAlpha = 1;
    const radius = storm ? 48 : 60;
    ctx.beginPath(); ctx.arc(sx, sy, radius, 0, TAU);
    ctx.fillStyle = p.sun; ctx.fill();
    ctx.save(); ctx.clip();
    for (let k = 0; k < 67; k++) {
      const y = sy - radius + rand() * radius * 2;
      const x = sx - radius + rand() * radius * 2;
      const w = 3 + rand()**2 * 40;
      ctx.globalAlpha = .25 + rand() * .39;
      ctx.fillStyle = p.paper;
      ctx.fillRect(x, y, w, .3 + rand() * .85);
    }
    ctx.restore();
    // The diminishing wing spans give the sky a scale against the breaker.
    const flockX=540+rand()*105, flockY=60+rand()*30;
    for (let i=0;i<(storm?2:3);i++) {
      const x=flockX+i*24+rand()*15,y=flockY+rand()*24;
      const span=9-i*2, tilt=rand()*2-1;
      ctx.beginPath();
      ctx.moveTo(x-span,y-2+tilt);
      ctx.quadraticCurveTo(x-span*.35,y-3+tilt,x,y+.7);
      ctx.quadraticCurveTo(x+span*.43,y-4-tilt,x+span,y-2.5-tilt);
      ctx.quadraticCurveTo(x+span*.49,y-2.5-tilt,x,y+2);
      ctx.quadraticCurveTo(x-span*.47,y-1.4+tilt,x-span,y-2+tilt);
      ctx.fillStyle=p.dark; ctx.fill();
    }
    if (storm) {
      ctx.strokeStyle=p.cloud;
      ctx.lineWidth=.7; ctx.globalAlpha=.55; ctx.beginPath();
      for (let i=0;i<145;i++) {
        const x=rand()*(W+40),y=rand()*350,len=4+rand()**2*32;
        ctx.moveTo(x,y); ctx.lineTo(x-len*.57,y+len);
      }
      ctx.stroke(); ctx.globalAlpha=1;
    }
  }

  function distantSea(ctx, p, rand, storm, shoal, pull, density) {
    const horizon = storm ? 345 : shoal ? 278 : 313;
    // Carve the far headlands into a continuous, uneven die at the waterline.
    for (let j = 0; j < 2; j++) {
      const phase = rand()*TAU;
      const line = [];
      for (let x = -5; x <= W+5; x += 5) {
        const rise = Math.pow(.5+.5*Math.sin(x*.008+phase),2);
        const rough = Math.sin(x*.047+phase)*3 + Math.sin(x*.106)*1.7;
        const y = horizon + j*10 - (8 + 19*rise + rough) * (j ? .70 : 1);
        line.push(point(x,y));
      }
      polygon(ctx, [...line, point(W+5,H),point(-5,H)], j ? p.far : p.mist);
    }
    const phase = rand()*TAU;
    const count = 3 + Math.round(density * 3);
    for (let k = 0; k < count; k++) {
      const y0 = horizon + k * 13;
      const curve = [];
      for (let x = -5; x<=W+5; x+=5) {
        const a = x*(.014 + k*.0007) + k*1.27 + phase + pull;
        const y = y0 + (4 + k*2.4) * Math.sin(a + Math.sin(a)*.48) + 2.2*Math.sin(3*a);
        curve.push(point(x,y));
      }
      polygon(ctx, [...curve,point(W+5,H),point(-5,H)], k%3===1 ? p.mid : p.sea);
      for (let j=0; j < 6; j++) {
        ctx.beginPath();
        const off = 1 + j*2;
        curve.forEach((v,i) => {
          const y = v.y+off+.5*Math.sin(i*.08+j);
          if (!i) ctx.moveTo(v.x,y); else ctx.lineTo(v.x,y);
        });
        ctx.strokeStyle = j%3 === 0 ? p.mist : p.mid;
        ctx.lineWidth = j===0 ? 2.1 : .9;
        ctx.stroke();
      }
    }
  }

  // Interpolating into a monotone, deep-water contour makes the lip uncurl
  // gradually as the gouges recede beneath the surface.
  function crossSection(edge, depth, phase) {
    const t = depth, ease = t*t*(3-2*t);
    return edge.map(({x, y, u}) => {
      const bottomX = mix(edge[0].x,edge[edge.length-1].x,u);
      const bottomY = 721 + 18*Math.sin(u*15+phase);
      const twist = Math.sin(t * Math.PI) * 24;
      return point(mix(x,bottomX,ease)-twist,
        mix(y,bottomY,t) + Math.sin(u*46 + t*10 + phase)*Math.sin(t*Math.PI)*2.8);
    });
  }

  function foam(ctx, edge, p, rand, strength, direction) {
    const cap = [];
    const start = 45, end = 158;
    for (let i=start; i<=end; i++) {
      const a = edge[i-1], b = edge[i+1], e = edge[i];
      const mag = Math.hypot(b.x-a.x,b.y-a.y);
      const tx=(b.x-a.x)/mag, ty=(b.y-a.y)/mag;
      const nx=ty*direction, ny=-tx*direction;
      const progress=(i-start)/(end-start);
      const env=Math.sin(progress*Math.PI)**.66;
      const width=env*(14+5.8*Math.sin(i*.38)+4.5*Math.cos(i*.79)+rand()*3.4)*strength;
      cap.push({x:e.x,y:e.y,tx,ty,nx,ny,env,width});
    }
    polygon(ctx, [
      ...cap.map(q=>point(q.x+q.nx*(q.width*.38+1.7),q.y+q.ny*(q.width*.38+1.7))),
      ...cap.slice().reverse().map(q=>point(q.x-q.nx*q.width*1.26,q.y-q.ny*q.width*1.26))
    ],p.cut);
    polygon(ctx, [
      ...cap.map(q=>point(q.x+q.nx*q.width*.38,q.y+q.ny*q.width*.38)),
      ...cap.slice().reverse().map(q=>point(q.x-q.nx*q.width,q.y-q.ny*q.width))
    ],p.light);

    for (let i=3;i<cap.length-2;i+=1+Math.floor(rand()*3)) {
      const q=cap[i], w=q.width, wind=1;
      const span=(3+rand()*14)*q.env*strength;
      if (w<1.3) continue;
      // Each small tongue has a rounded back, a swept tip and an incised crotch.
      const x=q.x+q.nx*w*.13, y=q.y+q.ny*w*.13;
      const tipX=x+q.nx*span+q.tx*5+wind*(1+rand()*5)*strength;
      const tipY=y+q.ny*span+q.ty*5+3*strength;
      ctx.fillStyle=p.light; ctx.beginPath();
      ctx.moveTo(x-q.tx*w*.57,y-q.ty*w*.57);
      ctx.bezierCurveTo(x-q.tx*w*.63+q.nx*span,y-q.ty*w*.63+q.ny*span,
        tipX+q.nx*3,tipY+q.ny*3,tipX,tipY);
      ctx.quadraticCurveTo(x+q.nx*w*.55,y+q.ny*w*.55,x+q.tx*w*.7,y+q.ty*w*.7);
      ctx.closePath(); ctx.fill();
      if (rand()>.22) {
        ctx.fillStyle=p.cut;
        ctx.beginPath();
        ctx.ellipse(x-q.nx*w*.62,y-q.ny*w*.62,Math.max(.4,w*.46),1.2,
          Math.atan2(q.ty,q.tx),0,TAU); ctx.fill();
      }
    }
    for (let i=0;i<156*strength;i++) {
      const q=cap[Math.floor(rand()*cap.length)];
      const flight = (4+rand()**1.5 * (42+q.env*20))*strength;
      const x=q.x+q.nx*flight + (rand()-.26)*flight*.95;
      const y=q.y+q.ny*flight + (rand()-.52)*flight*.68;
      const size=(.4+rand()**2*2.3)*strength;
      ctx.fillStyle=i%8===0 ? p.mid : p.light;
      ctx.beginPath(); ctx.ellipse(x,y,size,size*(1.15+rand()*.6),rand()-.5,0,TAU); ctx.fill();
    }
  }

  function breaker(ctx, p, rand, config, density, phase, sunX) {
    const {scaleX, scaleY, offsetX, baseline, foamScale, rear} = config;
    const drift = (sunX - .75) * 72 + 17*Math.sin(phase*1.3);
    const deform = m => {
      const head = Math.exp(-((m.x-411)**2/55000));
      return {
        x:offsetX + scaleX*(m.x+(1-(m.y-95)/345)*drift),
        y:baseline + (m.y-420)*scaleY + (2.1*Math.sin(m.x*.03+phase)+1.2*Math.sin(m.x*.072))*head,
        u:m.u
      };
    };
    const edge = master.map(deform);
    const cuts = flow.map(deform);
    const base=rear ? p.sea : p.dark;
    ctx.save();
    const outline = [...edge, point(edge[edge.length-1].x,H+200), point(edge[0].x,H+200)];
    polygon(ctx,outline,base);
    ctx.clip();

    // Broad streaks are ink partitions; the fine tapered strokes that follow
    // are the narrow clearings between them. Both follow the same water flow.
    const broad = rear ? [.04,.19,.34,.62] : [.03,.12,.24,.39,.55,.74,.9];
    for (let i=0;i<broad.length;i++) {
      const d=broad[i];
      const thickness=.016 + rand()*.036;
      const a=crossSection(cuts,d,phase);
      const b=crossSection(cuts,Math.min(.99,d+thickness),phase);
      polygon(ctx,[...a,...b.reverse()],i%3===0 ? p.mid : i%3===1 ? p.sea : p.ink);
    }
    const strokes=Math.round((rear ? 32 : 50) + density*(rear ? 27 : 55));
    ctx.lineCap='round';
    for (let k=0;k<strokes;k++) {
      const d=(k+.4+rand()*.3)/strokes;
      const line=crossSection(cuts,d,phase);
      const color = k%11 < 2 ? p.light : k%5<2 ? p.cut : k%3===1 ? p.sea : p.mid;
      // A single cut drifts in depth and tapers at both ends. Random omissions
      // are long enough to read as a human gouge even on a thumbnail.
      let i=0;
      while (i<line.length-1) {
        const n=Math.min(line.length-1,i+9+Math.floor(rand()*89));
        const half=(.43+rand()*.88)*(rear ? .74 : 1);
        const up=[], low=[];
        for (let j=i;j<=n;j++) {
          const prev=line[Math.max(0,j-1)], next=line[Math.min(line.length-1,j+1)];
          const dx=next.x-prev.x, dy=next.y-prev.y;
          const len=Math.hypot(dx,dy)||1;
          const width=half*(.14+.86*Math.sin(Math.PI*(j-i)/(n-i))**.46);
          const variation=1+.34*Math.sin(j*.64+phase+k*.31);
          const wx=dy/len*width*variation, wy=-dx/len*width*variation;
          up.push(point(line[j].x+wx,line[j].y+wy));
          low.push(point(line[j].x-wx,line[j].y-wy));
        }
        polygon(ctx,[...up,...low.reverse()],color);
        i=n+1+Math.floor(rand()*7);
      }
    }
    // A few short cuts follow the lip itself, where the main parallel gouges
    // turn down into the hollow. Keep their tips separate like a carved feather.
    const direction=Math.sign(scaleX);
    for (let j=0; j<7; j++) {
      const pts=[],back=[];
      const from=66+Math.floor(rand()*15), to=106+Math.floor(rand()*11);
      for (let i=from; i<=to; i++) {
        const t=(i-from)/(to-from);
        const offset=(4+j*2.45)*Math.sin(t*Math.PI)**.7;
        const e=edge[i], n=edge[i+1];
        const len=Math.hypot(n.x-e.x,n.y-e.y)||1;
        const nx=direction*(n.y-e.y)/len, ny=direction*(e.x-n.x)/len;
        const weight=(j%3===0?1.2:.68)*Math.sin(t*Math.PI);
        pts.push(point(e.x-nx*offset,e.y-ny*offset));
        back.push(point(e.x-nx*(offset+weight),e.y-ny*(offset+weight)));
      }
      polygon(ctx,[...pts,...back.reverse()],j%3===0?p.light:p.cut);
    }
    ctx.restore();
    foam(ctx,edge,p,rand,foamScale,direction);

    // The V-gouge enters from the hollow face. Each tapered cut bites through
    // the end of a different contour, then rejoins the white cap at the lip.
    function cut(shape, color) {
      ctx.beginPath();
      for (let i=0;i<shape.length;i++) {
        const values=shape[i];
        const pts=[];
        for(let j=0;j<values.length;j+=2) {
          const v=deform({x:values[j],y:values[j+1]});
          pts.push(v.x,v.y);
        }
        if(i===0) ctx.moveTo(...pts);
        else if(pts.length===2) ctx.lineTo(...pts);
        else if(pts.length===4) ctx.quadraticCurveTo(...pts);
        else ctx.bezierCurveTo(...pts);
      }
      ctx.closePath(); ctx.fillStyle=color; ctx.fill();
    }
    cut([[378,108],[396,109,413,122,435,146],[422,139],[416,137,412,132],
      [415,137],[401,122,387,111,378,108]],p.light);
    cut([[343,113],[372,105,404,127,428,159],[415,153],[407,147,400,136],
      [400,143],[377,119,361,115,343,113]],p.light);
    cut([[365,127],[383,129,399,145,413,163],[404,168],[403,159,394,149],
      [395,157],[384,141,375,134,365,127]],p.light);
    cut([[373,153],[385,157,393,165,401,177],[398,185],[394,178,390,174],
      [390,179],[384,166,378,158,373,153]],p.light);

    // Slim hooked slivers arc forward off the crest. One muted underprint
    // along their trailing edges keeps the spray legible against pale stock.
    const spray=[
      [[395,100],[412,93,429,99,444,110],[454,119],[443,115],[450,124,451,131],
        [440,114,430,112],[432,116],[421,105,408,99,395,100]],
      [[427,110],[451,108,469,124,476,140],[469,135],[477,143,478,154],
        [469,139,460,137],[463,141],[451,125,442,117,427,110]],
      [[450,130],[471,132,489,147,495,163],[489,157],[491,166,490,171],
        [483,155,474,151],[477,156],[469,145,461,137,450,130]],
      [[476,157],[489,155,503,169,505,184],[499,178],[503,187,501,190],
        [494,177,486,168,476,157]]
    ];
    ctx.save(); ctx.translate(0,1.45*foamScale);
    spray.forEach((path,i)=>cut(path,i===1 ? p.mid : p.cut));
    ctx.restore();
    spray.forEach(path=>cut(path,p.light));
  }

  function frontWater(ctx,p,rand,phase,storm,density,height) {
    // A dark foreground swell crosses the main breaker and places it in depth.
    const ridge=[];
    const y0=storm ? 455 : 503;
    const amp=(storm ? 58 : 30)*(0.75+height*.4);
    function level(x) {
      return y0+amp*Math.sin(x*.009+phase*.21)+15*Math.sin(x*.016+phase*.56)
        +4*Math.sin(x*.036+phase);
    }
    for (let x=-4;x<=W+4;x+=4) ridge.push(point(x,level(x)));
    polygon(ctx,[...ridge,point(W+4,H+1),point(-4,H+1)],p.ink);
    const count=24+Math.round(density*17);
    for(let j=0;j<count;j++){
      const offset=j*3.7;
      let x=-20;
      while(x<W){
        const length=25+rand()**.65*178;
        const step=5, pts=[], rev=[];
        const thick=(j%7===0 ? 1.6 : .45+rand()*.55);
        const end=Math.min(W+5,x+length);
        for(let u=x;u<=end+step;u+=step){
          const t=limit((u-x)/(end+step-x),0,1);
          const y=level(u+offset*.24)+offset+Math.sin(u*.018+j*.17)*offset*.076;
          const w=thick*(.1+.9*Math.sin(t*Math.PI)**.55);
          pts.push(point(u,y));rev.push(point(u,y+w*2));
        }
        polygon(ctx,[...pts,...rev.reverse()],j%8===0?p.light:j%3===0?p.cut:j%3===1?p.sea:p.mid);
        x=end+2+rand()*22;
      }
    }
  }

  function sandbanks(ctx,p,rand,phase,density,height,sunX,sunY) {
    // Each shallower bed overlaps the one beyond it. The incised level lines
    // flatten toward the horizon, like the contours on a sounding chart.
    const tide=(sunY-.29)*36, pull=(sunX-.75)*1.65;
    const wet=[p.mid,p.sea,p.mid,p.dark,p.sea,p.ink,p.dark];
    for(let k=0;k<7;k++) {
      const front=k/6, y0=291+k*38+k*k*1.4+tide;
      const shift=phase+pull+k*1.27;
      const amp=(3+front*32)*(.5+height*.95);
      function level(x) {
        const angle=x*(.009-front*.0053)+shift;
        return y0+amp*(Math.sin(angle+Math.sin(angle)*.45)+
          .31*Math.sin(angle*2.8+k*.25))+.75*Math.sin(x*.047+k);
      }
      const ridge=[];
      for(let x=-5;x<=W+5;x+=5)ridge.push(point(x,level(x)));
      polygon(ctx,[...ridge,point(W+5,H+15),point(-5,H+15)],wet[k]);
      const span=8+front*19+height*5;
      // Warm, pointed tongues of sand protrude into the water at low tide.
      const shore = ridge.map(q=>{
        const a=q.x*(.009-front*.0053)+shift;
        const width=span*(.055+.95*Math.max(0,.5+.5*Math.sin(a+.9))**2);
        return point(q.x,q.y+width);
      });
      polygon(ctx,[...ridge,...shore.slice().reverse()],k%2?p.paper:p.mist);
      const rows=Math.round(12+front*10+density*9);
      for(let j=0;j<rows;j++){
        const d=j*mix(1.65,2.8,front);
        let x=-45;
        while(x<W) {
          const length=12+rand()**.8*(59+front*94);
          const n=Math.ceil(length/5), pts=[],back=[];
          for(let i=0;i<=n;i++){
            const t=i/n,u=x+t*length;
            const y=level(u+d*.48)+d+Math.sin(u*.025+j*.29)*d*.052;
            const w=(j%7===0?1.3:.55+front*.35)*Math.sin(t*Math.PI)**.48;
            pts.push(point(u,y));back.push(point(u,y+w*1.8));
          }
          polygon(ctx,[...pts,...back.reverse()],j%11===0?p.light:j%5===0?p.cut:j%3===1?p.sea:p.mid);
          x+=length+4+rand()*17;
        }
      }
    }
  }

  function grain(ctx,p,rand) {
    ctx.save();
    for (const [color,alpha] of [[p.ink,.10],[p.light,.28]]) {
      ctx.fillStyle=color;
      ctx.globalAlpha=alpha;
      ctx.beginPath();
      for(let i=0;i<3400;i++){
        const x=rand()*W,y=rand()*H;
        const w=.4+rand()**3*3.2, h=.3+rand()*.85;
        ctx.rect(x,y,w,h);
      }
      ctx.fill();
    }
    ctx.restore();
  }

  function draw(ctx,width,height,state={}) {
    if (!ctx || !(width>0&&height>0)) return;
    const p=palettes[state.palette] || palettes.indigo;
    const seed=state.seed??12048;
    const rand=random(seed^0x93aa51);
    const storm=state.preset==='storm', shoal=state.preset==='shoal';
    const amplitude=limit((state.height??60)/100,0,1), density=limit((state.density??62)/100,0,1);
    const sx=limit(state.sunX??.75,.08,.92), sy=limit(state.sunY??.29,.12,.72);
    const phase=rand()*TAU;
    const leftShift=(rand()-.5)*105;
    ctx.save();
    ctx.scale(width/W,height/H);
    sky(ctx,p,sx*W,sy*H,random(seed^0x7bef4),storm);
    distantSea(ctx,p,random(seed^0x422ec),storm,shoal,(sx-.75)*1.6,density);
    if (shoal) {
      sandbanks(ctx,p,random(seed^0x86ad5),phase,density,amplitude,sx,sy);
      grain(ctx,p,random(seed^0x82a5f));
      ctx.restore(); return;
    }
    const scale=storm?(.85+rand()*.08):(.72+rand()*.16);
    const rear = {
      scaleX:-scale, scaleY:storm ? .58+amplitude*.54 : .30+amplitude*.22,
      offsetX:(storm?1144:985)+leftShift*.4, baseline:storm?437:414,
      foamScale:storm ? .96 : .59,rear:true
    };
    breaker(ctx,p,random(seed^0x32347),rear,density,phase+1,sx);
    const main = {
      scaleX:1.02, scaleY:.61+amplitude*.58
        +(.29-sy)*.18+(rand()-.5)*.12,
      offsetX:-33+leftShift, baseline:storm?410:425,
      foamScale:1.10,rear:false
    };
    if (storm) {main.scaleX=.92;main.offsetX-=65;main.scaleY+=.04;}
    breaker(ctx,p,random(seed^0x57a32),main,density,phase,sx);
    frontWater(ctx,p,random(seed^0xd724f),phase,storm,density,amplitude);
    grain(ctx,p,random(seed^0x82a5f));
    ctx.restore();
  }

  globalThis.TideArt=Object.freeze({draw});
})();
