/* Original botanical cuts for Pocketfold. All measurements are in plate units. */
(() => {
  'use strict';

  const TAU = Math.PI * 2;
  const point = (x, y) => ({ x, y });
  const clamp = t => Math.max(0, Math.min(1, t));

  function cubic([a, b, c, d], t) {
    const u = 1 - t;
    return point(u*u*u*a[0] + 3*u*u*t*b[0] + 3*u*t*t*c[0] + t*t*t*d[0],
                 u*u*u*a[1] + 3*u*u*t*b[1] + 3*u*t*t*c[1] + t*t*t*d[1]);
  }

  function stroke(ctx, color, width, curve) {
    ctx.beginPath();
    ctx.moveTo(...curve[0]);
    ctx.bezierCurveTo(...curve[1], ...curve[2], ...curve[3]);
    ctx.strokeStyle = color;
    ctx.lineWidth = width;
    ctx.stroke();
  }

  function ellipse(ctx, color, x, y, rx, ry, angle = 0) {
    ctx.fillStyle = color;
    ctx.beginPath();
    ctx.ellipse(x, y, rx, ry, angle, 0, TAU);
    ctx.fill();
  }

  function shape(ctx, color, path) {
    ctx.fillStyle = color;
    ctx.fill(new Path2D(path));
  }

  function local(ctx, x, y, angle, scale, draw) {
    ctx.save();
    ctx.translate(x, y);
    ctx.rotate(angle);
    ctx.scale(scale, scale);
    draw();
    ctx.restore();
  }

  // An engraved lanceolate leaf. The local x axis follows the midrib.
  function lance(ctx, ink, paper, x, y, angle, length, width, bend = -0.1) {
    local(ctx, x, y, angle, 1, () => {
      const rise = length * bend;
      ctx.fillStyle = ink;
      ctx.beginPath();
      ctx.moveTo(0, 0);
      ctx.bezierCurveTo(length*.22, -width*.95, length*.65, -width*.95+rise, length, rise);
      ctx.bezierCurveTo(length*.67, width*.7+rise, length*.28, width*1.14, 0, 0);
      ctx.fill();
      stroke(ctx, paper, .72, [[length*.065,0],[length*.27,width*.12],
                              [length*.68,rise-width*.07],[length*.91,rise]]);
      for (let j = 1; j < 6; j++) {
        const t = j/7;
        const base = length*t;
        const mid = rise*t*t;
        const span = width * Math.sin(t*Math.PI) * .56;
        stroke(ctx, paper, .42, [[base,mid],[base+length*.025,mid],
               [base+length*.105,mid-span*.7],[base+length*.135,mid-span]]);
      }
    });
  }

  function fernPinna(ctx, ink, paper, x, y, angle, len, handedness) {
    local(ctx, x, y, angle, 1, () => {
      ctx.scale(1, handedness);
      const bow = -len*.10;
      const n = Math.max(3, Math.round(len/3.1));
      const width = Math.max(1, len*.156);
      const shoulder = t => width * Math.pow(Math.sin(Math.PI*Math.pow(t,.83)), .76) * (1-.32*t);
      const mid = t => bow * Math.sin(t*Math.PI*.65);
      ctx.fillStyle = ink;
      ctx.beginPath();
      ctx.moveTo(0, 0);
      for (let i=0; i<n; i++) {
        const t = (i+.42)/n, next=(i+.84)/n;
        ctx.quadraticCurveTo(len*t, mid(t)-shoulder(t)*.47,
                             len*Math.min(1,t+.90/n), mid(t)-shoulder(t));
        ctx.lineTo(len*next, mid(next)-shoulder(next)*.35);
      }
      ctx.lineTo(len, mid(1));
      for (let i=n-1; i>=0; i--) {
        const t=(i+.30)/n, next=(i+.72)/n;
        ctx.lineTo(len*next, mid(next)+shoulder(next)*.38);
        ctx.lineTo(len*Math.min(1,t+.82/n), mid(t)+shoulder(t)*.96);
        ctx.quadraticCurveTo(len*t,mid(t)+shoulder(t)*.6,len*i/n,mid(i/n)+shoulder(i/n)*.30);
      }
      ctx.closePath();
      ctx.fill();
      if (len > 11) {
        stroke(ctx,paper,.47,[[len*.06,mid(.06)],[len*.25,mid(.29)],
                               [len*.60,mid(.63)],[len*.90,mid(.90)]]);
      }
    });
  }

  function frond(ctx, ink, paper, spine, spread, pairs, bare) {
    const start = spine[0], tip = spine[3];
    stroke(ctx, ink, 2.05, [start,spine[1],spine[2],tip]);
    for (let i=0; i<pairs; i++) {
      const t = bare + (1-bare)*i/pairs;
      const s = (t-bare)/(1-bare);
      for (const side of [-1,1]) {
        const at = t + (side>0 ? .010 : 0);
        const p = cubic(spine,at), q=cubic(spine,clamp(at+.012));
        const theta = Math.atan2(q.y-p.y,q.x-p.x);
        const size = spread * (0.29 + .81*Math.sin(Math.PI*Math.pow(s+.018,.77))) *
                     (1-.67*s) * (1 + .045*Math.sin(i*2.3+side));
        const angle = theta + side*(1.08-.51*s+.09*Math.sin(i*.73));
        fernPinna(ctx,ink,paper,p.x,p.y,angle,size,side);
      }
    }
    const p = cubic(spine,.96);
    fernPinna(ctx,ink,paper,p.x,p.y,Math.atan2(tip[1]-p.y,tip[0]-p.x),8.4,1);
    stroke(ctx,paper,.54,[start,spine[1],spine[2],tip]);
  }

  function fern(ctx, ink, accent, paper) {
    frond(ctx,ink,paper,[[74,215],[71,170],[38,143],[13,92]],30,15,.18);
    frond(ctx,ink,paper,[[70,218],[92,163],[143,130],[186,78]],36,18,.17);
    frond(ctx,ink,paper,[[67,219],[89,151],[58,91],[117,9]],48,23,.13);
  }

  function petal(ctx, ink, paper, path, cuts) {
    shape(ctx, ink, path);
    for (const curve of cuts) stroke(ctx, paper, .84, curve);
  }

  function poppy(ctx, ink, accent, paper) {
    stroke(ctx,ink,2.5,[[81,214],[71,170],[115,141],[94,96]]);
    stroke(ctx,ink,1.6,[[80,200],[65,167],[50,147],[56,128]]);
    stroke(ctx,ink,1.6,[[88,166],[113,157],[128,140],[151,140]]);
    shape(ctx,ink,'M55 138 Q48 136 49 128 Q49 123 56 113 Q61 120 61 127 Q63 134 55 138Z');
    stroke(ctx,paper,.8,[[54,133],[52,127],[56,123],[56,117]]);
    shape(ctx,ink,'M146 141 Q150 133 163 134 Q171 135 173 141 Q173 146 166 149 Q155 151 146 141Z');
    stroke(ctx,paper,.8,[[151,139],[157,136],[165,136],[169,140]]);
    // Folded back petals, two cupped foreground petals and a ring of stamens.
    petal(ctx,ink,paper,'M98 94 C80 85 48 64 49 42 Q48 38 54 39 Q58 33 62 36 Q68 29 73 33 Q77 28 82 33 Q89 28 95 35 C103 41 111 62 98 94Z',[
      [[94,85],[75,66],[72,48],[69,37]],[[92,80],[83,60],[85,47],[81,36]],
      [[89,83],[72,71],[59,54],[55,43]],[[97,78],[98,62],[94,42],[88,36]]]);
    petal(ctx,ink,paper,'M95 95 C97 65 99 42 118 31 Q124 24 129 29 Q136 22 141 30 Q147 29 150 37 Q158 38 159 46 C166 65 135 88 95 95Z',[
      [[101,84],[112,65],[121,41],[126,33]],[[106,84],[125,69],[139,49],[144,37]],
      [[109,82],[130,73],[148,60],[154,48]],[[101,75],[105,59],[111,44],[117,37]]]);
    petal(ctx,ink,paper,'M98 94 C61 100 32 79 31 61 Q30 55 36 55 Q39 49 46 52 Q51 48 57 53 C75 54 88 67 98 94Z',[
      [[89,88],[68,86],[47,72],[37,60]],[[90,85],[68,78],[61,64],[49,56]],
      [[80,89],[61,88],[48,78],[43,75]]]);
    petal(ctx,ink,paper,'M94 95 C108 78 128 72 147 76 Q158 73 161 80 Q168 80 168 87 Q172 90 167 96 C151 116 115 112 94 95Z',[
      [[104,96],[119,88],[142,85],[156,82]],[[108,99],[124,98],[146,93],[163,87]],
      [[113,102],[128,107],[149,101],[157,97]]]);
    for (let i=0;i<22;i++) {
      const a = i*TAU/22, r=12+2*Math.sin(i*4);
      const x=97+Math.cos(a)*r, y=89+Math.sin(a)*r*.58;
      stroke(ctx,paper,.88,[[97,91],[97,89],[x,y+1],[x,y]]);
      ellipse(ctx,paper,x,y,1.35,.85,a);
    }
    ellipse(ctx,ink,97,90,6.1,3.6,-.22);
    stroke(ctx,paper,.9,[[94,90],[96,87],[99,88],[101,88]]);
  }

  function ginkgoLeaf(ctx, ink, paper, x, y, angle, size) {
    local(ctx,x,y,angle,size,() => {
      const fan = 'M0 0 C-10 -15 -39 -23 -47 -46 Q-51 -55 -46 -56 Q-45 -62 -39 -60 Q-36 -66 -31 -63 Q-26 -69 -22 -65 Q-16 -70 -12 -65 Q-8 -65 -5 -50 L-1 -36 Q0 -58 5 -66 Q9 -72 13 -68 Q19 -72 22 -68 Q29 -72 34 -66 Q42 -70 46 -63 Q54 -62 52 -55 Q57 -48 52 -42 C41 -23 12 -16 0 0Z';
      shape(ctx,ink,fan);
      ctx.save();
      ctx.clip(new Path2D(fan));
      for(let i=-9;i<=9;i++) {
        const k=i/9, endX = k*53, endY=-68+19*Math.abs(k)**2;
        stroke(ctx,paper, i%3===0 ? .9:.56, [[0,-1],[endX*.16,-18],[endX*.84,endY+18],[endX,endY]]);
        if(i%2===0) stroke(ctx,paper,.47,[[endX*.52,-39],[endX*.65,-47],
          [endX*.87-3,endY+8],[endX-3,endY]]);
      }
      ctx.restore();
    });
  }

  function ginkgo(ctx,ink,accent,paper) {
    stroke(ctx,ink,3.0,[[62,214],[76,193],[98,140],[123,91]]);
    stroke(ctx,ink,1.6,[[84,171],[74,160],[68,143],[54,121]]);
    stroke(ctx,ink,1.7,[[101,139],[119,139],[139,141],[153,133]]);
    stroke(ctx,ink,1.4,[[112,112],[106,98],[100,86],[94,69]]);
    ginkgoLeaf(ctx,ink,paper,54,121,-.62,.79);
    ginkgoLeaf(ctx,ink,paper,153,134,.66,.70);
    ginkgoLeaf(ctx,ink,paper,94,69,-.65,.69);
    ginkgoLeaf(ctx,ink,paper,124,91,.37,1.02);
    stroke(ctx,paper,.6,[[65,211],[75,190],[95,148],[107,128]]);
  }

  function cloverLeaflet(ctx,ink,paper,x,y,angle,sz) {
    local(ctx,x,y,angle,sz,() => {
      shape(ctx,ink,'M0 0 C-6 -7 -24 -16 -24 -33 C-24 -45 -9 -51 -3 -41 L0 -37 Q5 -52 17 -45 C37 -35 17 -10 0 0Z');
      stroke(ctx,paper,.83,[[0,-1],[1,-17],[-1,-29],[0,-38]]);
      for(let i=0;i<5;i++) {
        const t=i*4.5;
        stroke(ctx,paper,.54,[[-.5,-6-t],[-4,-10-t],[-11,-12-t],[-16+i*.8,-15-t]]);
        stroke(ctx,paper,.54,[[1,-8-t],[7,-11-t],[12,-16-t],[15-i*.7,-18-t]]);
      }
      shape(ctx,paper,'M-19 -29 Q-11 -24 0 -22 Q10 -25 19 -30 Q12 -22 1 -18 Q-10 -20 -19 -29Z');
    });
  }

  function trefoil(ctx,ink,paper,x,y,angle,size) {
    for(const offset of [-1.18,.05,1.35]) cloverLeaflet(ctx,ink,paper,x,y,angle+offset,size);
  }

  function clover(ctx,ink,accent,paper) {
    stroke(ctx,ink,2.7,[[86,212],[102,178],[90,135],[103,80]]);
    stroke(ctx,ink,1.8,[[91,194],[82,157],[71,152],[57,140]]);
    stroke(ctx,ink,1.8,[[96,169],[108,148],[130,141],[151,130]]);
    trefoil(ctx,ink,paper,103,81,.12,1.20);
    trefoil(ctx,ink,paper,57,141,-.51,.85);
    trefoil(ctx,ink,paper,151,131,.68,.81);
  }

  function grassHead(ctx,ink,paper,curve,width,pairs) {
    stroke(ctx,ink,1.1,curve);
    for(let i=0;i<pairs;i++) {
      const t=i/pairs, p=cubic(curve,t), q=cubic(curve,t+.01);
      const a = Math.atan2(q.y-p.y,q.x-p.x);
      const w=width*(.40+.60*Math.sin(Math.PI*t)**.6);
      for (const side of [-1,1]) {
        const angle=a+side*(.68+.12*Math.sin(i*2));
        local(ctx,p.x,p.y,angle,1,() => {
          ellipse(ctx,ink,w*.48,0,w*.59,w*.18);
          stroke(ctx,ink,.59,[[w*.6,-.3],[w*1.3,-.4],[w*2,-side*.8],[w*(2.33+.18*Math.sin(i)), -side*1.1]]);
          if (i%2===0) stroke(ctx,paper,.41,[[w*.25,0],[w*.4,-.45],[w*.69,-.5],[w*.82,-.35]]);
        });
      }
    }
  }

  function grass(ctx,ink,accent,paper) {
    for(const curve of [
      [[81,216],[83,170],[85,139],[91,103]],
      [[84,214],[95,180],[109,161],[135,117]],
      [[83,215],[74,190],[66,163],[51,134]]
    ]) stroke(ctx,ink,1.8,curve);
    shape(ctx,ink,'M83 204 Q75 159 38 126 Q60 140 79 175 Q80 178 83 204Z');
    shape(ctx,ink,'M87 201 Q112 166 152 153 Q123 168 87 205Z');
    shape(ctx,ink,'M85 177 Q91 128 121 83 Q108 110 85 177Z');
    grassHead(ctx,ink,paper,[[91,107],[93,84],[96,53],[111,25]],10.5,25);
    grassHead(ctx,ink,paper,[[132,122],[147,98],[156,82],[177,64]],8.4,19);
    grassHead(ctx,ink,paper,[[52,136],[44,117],[36,95],[27,74]],7.1,19);
  }

  function cosmosFlower(ctx,ink,paper,x,y,size,rotation) {
    local(ctx,x,y,rotation,size,() => {
      for(let i=0;i<8;i++) {
        local(ctx,0,0,i*TAU/8,1,() => {
          petal(ctx,ink,paper,'M-2 -4 C-10 -12 -15 -25 -12 -36 Q-11 -42 -7 -40 L-4 -45 L0 -41 L5 -45 L8 -40 Q14 -41 14 -35 C16 -22 8 -9 3 -4Z',[
            [[-2,-8],[-5,-17],[-9,-28],[-8,-36]],[[1,-11],[2,-21],[2,-31],[4,-38]],
            [[4,-10],[9,-21],[11,-29],[11,-33]]]);
        });
      }
      ellipse(ctx,paper,0,0,9.8,9.8);
      ellipse(ctx,ink,0,0,8.8,8.8);
      for(let i=0;i<24;i++) {
        const a=i*2.39996,r=Math.sqrt(i/24)*7.6;
        ellipse(ctx,paper,r*Math.cos(a),r*Math.sin(a),.84,.62,a);
      }
    });
  }

  function cosmos(ctx,ink,accent,paper) {
    stroke(ctx,ink,2.1,[[88,216],[84,172],[93,111],[86,62]]);
    stroke(ctx,ink,1.55,[[88,180],[101,147],[135,135],[147,109]]);
    stroke(ctx,ink,1.45,[[89,168],[74,153],[66,132],[46,125]]);
    for(const [x,y,a,s] of [[88,189,-2.22,1],[90,161,-.91,.84],[85,168,-2.59,.64]]) {
      local(ctx,x,y,a,s,() => {
        stroke(ctx,ink,1.1,[[0,0],[14,0],[30,0],[44,-2]]);
        for(let i=1;i<=5;i++) for(const side of [-1,1]) {
          const len=14-i;
          stroke(ctx,ink,.9,[[6*i,0],[6*i+4,side*3],[6*i+7,side*len],[6*i+12,side*(len+2)]]);
        }
      });
    }
    cosmosFlower(ctx,ink,paper,86,62,1.04,-.15);
    cosmosFlower(ctx,ink,paper,147,109,.62,.12);
    shape(ctx,ink,'M49 128 Q36 128 32 114 Q46 110 51 122Z');
    stroke(ctx,paper,.72,[[48,124],[43,122],[39,118],[36,116]]);
  }

  function oakLeaf(ctx,ink,paper) {
    shape(ctx,ink,'M63 135 Q60 123 43 123 Q30 123 32 115 Q33 111 28 111 Q17 111 19 103 Q22 99 34 102 Q36 102 30 95 Q17 84 23 79 Q27 75 37 81 Q43 86 45 84 Q47 82 39 73 Q29 64 34 59 Q39 55 46 60 Q52 67 52 64 Q46 48 54 48 Q61 47 66 62 Q72 46 78 53 Q82 60 75 72 Q73 79 77 76 Q90 66 94 72 Q97 78 87 87 Q77 96 81 97 Q96 92 97 100 Q95 107 82 111 Q77 113 76 120 Q75 131 63 135Z');
    stroke(ctx,paper,1.05,[[65,132],[63,115],[61,86],[56,57]]);
    for(const curve of [
      [[64,121],[56,112],[45,108],[29,105]],[[62,113],[57,102],[42,94],[29,85]],
      [[61,98],[55,87],[49,77],[40,66]],[[64,122],[69,116],[78,108],[89,103]],
      [[61,105],[64,91],[78,84],[88,76]],[[59,87],[61,78],[70,66],[75,58]]
    ]) stroke(ctx,paper,.65,curve);
  }

  function nut(ctx,ink,paper,x,y,angle,s) {
    local(ctx,x,y,angle,s,() => {
      shape(ctx,ink,'M-23 1 Q-25 17 -15 33 Q-9 43 0 47 L2 51 L5 46 Q27 34 25 2 Q5 -9 -23 1Z');
      for(let j=0;j<5;j++) {
        const x=-18+j*3.3;
        stroke(ctx,paper,j===0?1.25:.7,[[x,6],[x-1,18],[x+2,32],[-2+j*.7,40]]);
      }
      shape(ctx,ink,'M-29 2 Q-27 -17 -12 -24 Q-2 -28 7 -25 Q22 -23 28 -6 Q30 3 25 8 Q2 16 -25 8 Q-30 7 -29 2Z');
      stroke(ctx,paper,1.13,[[-25,5],[-14,11],[15,12],[25,5]]);
      for(let row=0; row<5;row++) {
        const span=[9,16,21,24,25][row], y=-22+row*5.5;
        for(let x=-span+1; x<span-3;x+=6.4) {
          stroke(ctx,paper,.77,[[x,y],[x+.8,y+2.4],[x+3,y+4.3],[x+5.5,y+.5]]);
        }
      }
    });
  }

  function acorn(ctx,ink,accent,paper) {
    stroke(ctx,ink,3.3,[[49,210],[68,178],[78,131],[115,61]]);
    stroke(ctx,ink,2.1,[[74,158],[72,148],[64,141],[62,130]]);
    stroke(ctx,ink,2.3,[[91,118],[111,105],[121,101],[133,109]]);
    stroke(ctx,ink,2,[[107,77],[119,63],[132,55],[141,58]]);
    oakLeaf(ctx,ink,paper);
    nut(ctx,ink,paper,143,73,-.51,.71);
    nut(ctx,ink,paper,138,135,-.05,1.0);
    stroke(ctx,paper,.69,[[51,207],[61,186],[76,145],[87,128]]);
  }

  function sprig(ctx,ink,accent,paper) {
    const branch=[[46,211],[58,167],[111,114],[149,38]];
    stroke(ctx,ink,2.55,branch);
    const leaves = [
      [.14,-2.18,53,9,-.13],[.19,-.16,58,9,.04],
      [.33,-1.94,54,9.3,-.11],[.40,-.05,61,9.4,-.14],
      [.51,-2.04,52,8.8,-.22],[.60,-.22,55,8.4,-.15],
      [.70,-1.94,47,8.4,-.14],[.78,-.48,44,7.0,-.14],
      [.87,-1.80,38,7.1,-.13],[.93,-.68,36,6.6,-.17]
    ];
    for(const [t,a,l,w,b] of leaves) {
      const p=cubic(branch,t);
      lance(ctx,ink,paper,p.x,p.y,a,l,w,b);
    }
    for(const [t,dx,dy,a] of [[.33,18,11,-.3],[.55,-8,15,.25],[.74,15,7,-.55]]) {
      const p=cubic(branch,t), x=p.x+dx,y=p.y+dy;
      stroke(ctx,ink,1.05,[[p.x,p.y],[p.x+dx*.3,p.y],[x,y-8],[x,y]]);
      ellipse(ctx,ink,x,y+7,5.6,8.5,a);
      stroke(ctx,paper,.8,[[x-1,y+1],[x-4,y+2],[x-4,y+5],[x-4,y+7]]);
    }
  }

  const specimens = { fern, poppy, ginkgo, clover, grass, cosmos, acorn, sprig };
  const plates = {
    fern:[1,1,203,224], poppy:[25,21,154,200], ginkgo:[-7,8,217,211],
    clover:[7,15,188,205], grass:[11,6,186,218], cosmos:[26,10,154,212],
    acorn:[12,33,165,183], sprig:[22,13,166,204]
  };

  function draw(ctx, artId, x, y, w, h, ink, accent, paper) {
    if (!(w > 0 && h > 0) || !Object.hasOwn(specimens, artId)) return;
    const [left,top,width,height] = plates[artId];
    const scale = Math.min(w/width,h/height);
    ctx.save();
    ctx.beginPath();
    ctx.rect(x,y,w,h);
    ctx.clip();
    ctx.translate(x+(w-width*scale)/2,y+(h-height*scale)/2);
    ctx.scale(scale,scale);
    ctx.translate(-left,-top);
    ctx.lineCap = 'round';
    ctx.lineJoin = 'round';
    specimens[artId](ctx,ink,accent,paper);
    ctx.restore();
  }

  window.PocketArt = Object.freeze({ draw });
})();
