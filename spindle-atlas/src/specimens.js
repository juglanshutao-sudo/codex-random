(() => {
  const round = value => Number(value.toFixed(2));
  const point = ([x, y]) => round(x) + ',' + round(y);
  const phase = value => ((Math.trunc(Number(value) || 0) % 12) + 12) % 12;
  const path = (d, attributes = '') => '<path d="' + d + '" ' + attributes + '/>';
  const line = (d, color, width) =>
    path(d, 'fill="none" stroke="' + color + '" stroke-width="' + width + '"');

  // Hip, shoulder, skull, two ear tips, then the joints of each visible leg.
  // The feet remain on the same ground line through compression and toe-off.
  const gallop = [
    [[-17,7],[6,8],[15,0],[6,-29],[-5,-21],[-5,17],[-22,24],[-6,25],[6,16],[12,24],[20,25]],
    [[-15,10],[5,11],[14,4],[1,-24],[-11,-15],[-4,19],[-21,24],[-3,25],[6,19],[13,25],[22,25]],
    [[-15,8],[7,3],[17,-5],[0,-31],[-10,-22],[-7,17],[-25,21],[-14,25],[9,12],[17,16],[24,13]],
    [[-14,0],[10,-6],[21,-11],[-1,-32],[-10,-24],[-14,9],[-32,15],[-40,21],[14,3],[24,0],[31,-3]],
    [[-12,-5],[12,-7],[23,-10],[-1,-28],[-9,-20],[-20,0],[-35,7],[-46,10],[18,-1],[33,-5],[44,-7]],
    [[-13,-6],[12,-4],[24,-6],[0,-25],[-7,-17],[-20,4],[-34,4],[-44,7],[18,2],[32,6],[42,8]],
    [[-16,-6],[9,0],[20,-1],[-1,-24],[-10,-20],[-15,6],[-29,9],[-37,13],[14,8],[25,17],[34,19]],
    [[-18,-5],[6,4],[17,4],[1,-24],[-9,-21],[-9,7],[-22,12],[-19,18],[10,13],[17,24],[26,25]],
    [[-19,-3],[4,7],[15,6],[6,-23],[-4,-22],[-6,8],[-17,17],[-4,23],[6,15],[11,24],[20,25]],
    [[-18,0],[3,8],[14,5],[10,-25],[0,-23],[-2,12],[-12,20],[4,24],[5,16],[5,23],[13,24]],
    [[-16,3],[4,7],[14,2],[13,-29],[1,-24],[-2,14],[-14,23],[2,25],[4,15],[4,20],[11,20]],
    [[-16,5],[5,7],[15,0],[11,-30],[-2,-23],[-3,16],[-19,24],[-3,25],[5,16],[8,22],[16,23]]
  ];

  const fur = {
    ink: '#503128', shadow: '#ae6540', body: '#df9a58',
    light: '#f5cf92', paper: '#ffe3ae', cut: '#925332'
  };

  function longEar(base, tip, width, front) {
    const dx = tip[0] - base[0], dy = tip[1] - base[1];
    const length = Math.hypot(dx, dy);
    const nx = -dy / length, ny = dx / length;
    const earPoint = (t, w) => point([base[0] + t*dx + w*nx, base[1] + t*dy + w*ny]);
    const outline = 'M' + earPoint(0,-1.7) + 'Q' + earPoint(.52,-width) + ' ' +
      earPoint(1,0) + 'Q' + earPoint(1.07,2) + ' ' + earPoint(.88,2.6) +
      'Q' + earPoint(.35,width) + ' ' + earPoint(0,2.1) + 'Z';
    const inside = 'M' + earPoint(.13,.1) + 'Q' + earPoint(.53,-1.5) + ' ' +
      earPoint(.9,.3) + 'Q' + earPoint(.52,2.35) + ' ' + earPoint(.13,.1) + 'Z';
    return path(outline, 'fill="' + (front ? fur.light : fur.shadow) + '"') +
      path(inside, 'fill="' + (front ? fur.cut : fur.ink) + '" stroke="none"');
  }

  // A smooth tapered outline, articulated at the knee, hock and toes.
  function limb(joints, widths, color, far) {
    const spans=[];
    for(let i=1;i<joints.length;i++) {
      const a=joints[i-1], b=joints[i], ra=widths[i-1], rb=widths[i];
      const dx=b[0]-a[0], dy=b[1]-a[1], length=Math.hypot(dx,dy) || 1;
      const nx=-dy/length, ny=dx/length;
      const edge=(p,r)=>point([p[0]+r*nx,p[1]+r*ny]);
      spans.push('M'+edge(a,ra)+'L'+edge(b,rb)+'A'+rb+','+rb+' 0 0 0 '+edge(b,-rb)+
        'L'+edge(a,-ra)+'A'+ra+','+ra+' 0 0 0 '+edge(a,ra)+'Z');
    }
    // Paint the outlined segments together, then cover their internal seams.
    const outline=spans.map(d=>path(d)).join('');
    return '<g fill="'+color+'" stroke-width="'+(far ? .8 : 1)+'">'+outline+
      '<g stroke="none">'+outline+'</g></g>';
  }

  function bodyAt(hip, shoulder, content) {
    const dx=shoulder[0]-hip[0], dy=shoulder[1]-hip[1], len=Math.hypot(dx,dy);
    const transform = [dx/26,dy/26,-dy/len,dx/len,...hip].map(round).join(' ');
    return '<g transform="matrix('+transform+')">'+content+'</g>';
  }

  globalThis.SA_hare = function SA_hare(poseIndex) {
    const i=phase(poseIndex);
    const [hip,shoulder,skull,ear,farEar,knee,hock,hindToe,elbow,wrist,foreToe]=gallop[i];
    const [hx,hy]=hip, [sx,sy]=shoulder, [cx,cy]=skull;
    const shift=([x,y],dx,dy)=>[x+dx,y+dy];
    const next=gallop[(i+1)%12];
    const farHind=[hip,shift(next[5],-2,-1),shift(next[6],1,-3),shift(next[7],3,-3)];
    const farFore=[shoulder,shift(next[8],-2,-1),shift(next[9],-4,-2),shift(next[10],-4,-2)];
    const torso=path('M-10,2C-12,-7 -7,-13 1,-13C10,-14 16,-8 23,-7Q29,-8 32,-4Q35,3 29,8Q26,12 19,9Q13,7 7,10C-2,14 -10,12 -10,2Z','fill="'+fur.body+'"')+
      path('M-9,4Q-5,11 3,8Q10,4 15,6Q23,11 29,6Q27,12 19,9Q13,7 7,10Q-4,15 -9,6Z','fill="'+fur.light+'" stroke="none"')+
      line('M-7,-4Q-3,-12 5,-10M-5,-3Q-1,-10 5,-8M7,-10l3,1.5M13,-8l2,1M16,-7l2,1',fur.cut,.7)+
      line('M-5,-7Q-1,-12 3,-11M6,-8.9l2.6,1.2M11,-7.9l1.9,1M18,-6l2,1M7,6.5l1.7,-.9M11,5.8l1.8,-.5',fur.light,.75);
    const tail=bodyAt(hip,shoulder,
      path('M-7,1Q-12,0 -17,-4Q-19,-1 -17,2L-19,2Q-17,9 -8,8Z','fill="'+fur.paper+'"')+
      line('M-16,3l4,2M-15,5l3,1',fur.cut,.65));
    const neck=path('M'+point([sx-3,sy-5])+'Q'+point([sx+1,sy-6])+' '+point([cx-5,cy-6])+
      'L'+point([cx+3,cy+3])+'Q'+point([sx+8,sy+3])+' '+point([sx+4,sy+7])+'Z','fill="'+fur.body+'"');
    const face=path('M-7,-1Q-8,-7 -3,-8Q1,-10 5,-7Q8,-5 9,-2L12,0Q15,1 12,3L9,4Q6,7 2,6L-1,8Q-1,6 -4,6L-3,4Q-7,4 -7,-1Z','fill="'+fur.light+'"')+
      path('M-6,2Q-1,5 3,2Q6,0 11,1L13,1Q13,4 9,4Q4,8 0,5L-2,6Z','fill="'+fur.paper+'" stroke="none"')+
      path('M-3,-5Q1,-8 5,-5Q1,-6 -3,-3Z','fill="'+fur.cut+'" stroke="none"')+
      path('M-.3,-3Q1,-5.4 3.5,-3.4Q2.6,-.7 .5,-1.5Z','fill="'+fur.ink+'" stroke="none"')+
      '<circle cx="2.1" cy="-3.35" r=".5" fill="'+fur.paper+'" stroke="none"/>'+
      path('M10.4,.15Q13,-.2 13.1,1Q13.1,2.1 11.9,2.5Z','fill="'+fur.ink+'" stroke="none"')+
      line('M11.8,2.5Q11,4.6 8.4,4.1M-4,.4l2,-1M-3,1.6l1.9,-.9M6.8,1.8h.25M8.3,2.4h.25M7.2,3.1h.25',fur.cut,.64);
    const haunchMarks = 'M'+point([hx-6,hy+1])+'Q'+point([hx-4,hy-6])+' '+point([hx+3,hy-5])+
      'M'+point([hx-5,hy+3])+'Q'+point([hx-3,hy-3])+' '+point([hx+1,hy-3]);
    return '<g stroke="'+fur.ink+'" stroke-width="1.05" stroke-linecap="round" stroke-linejoin="round">'+
      limb(farHind,[5.6,4,1.7,1.1],fur.shadow,true)+limb(farFore,[3.3,2.4,1.45,1],fur.shadow,true)+
      longEar([cx-5,cy-4],farEar,4.2,false)+tail+neck+
      limb([shoulder,elbow,wrist,foreToe],[3.5,2.4,1.35,.95],fur.light,false)+bodyAt(hip,shoulder,torso)+
      limb([shift(hip,-3,1),knee,hock,hindToe],[6.5,4.6,1.55,.95],fur.body,false)+
      path('M'+point([hx-7,hy-3])+'Q'+point([hx,hy-7])+' '+point([hx+4,hy+2])+'L'+point([hx+3,hy+5])+'Q'+point([hx-2,hy+5])+' '+point([hx-8,hy+2])+'Z','fill="'+fur.body+'" stroke="none"')+
      line(haunchMarks,fur.cut,.85)+
      line('M'+point([hx-3,hy+3])+'l2,-2m.2,2.6 1.5,-1.4m.7,2.2 1.3,-1.2',fur.light,.8)+
      line('M'+point([sx-2,sy-2])+'q3,1 4,4m-6,-2 2,3',fur.cut,.75)+
      longEar([cx-2,cy-5],ear,4.4,true)+'<g transform="translate('+cx+' '+cy+')">'+face+'</g></g>';
  };

  // The bell narrows and lengthens in its power stroke, then opens slowly.
  // The arms lag behind the motion of the rim.
  const pulse = [
    [30,23,-1], [31,23,0], [32,22,1], [30,24,-2],
    [26,27,-5], [22,28,-8], [19,28,-10], [20,27,-9],
    [22,26,-7], [25,25,-5], [27,24,-3], [29,23,-2]
  ];
  const sea = { ink:'#563d45', shade:'#c07569', pink:'#e8a189', flesh:'#f6c4a5',
    ivory:'#ffe3c4', ice:'#b9d9d6', blue:'#87aebd' };

  function oralArm(rootX,rootY,length,spread,clock,thickness,color) {
    const left=[],right=[],vein=[];
    const steps=28;
    for(let j=0;j<=steps;j++) {
      const t=j/steps;
      const ripple = Math.sin(t*8.8 + clock) - Math.sin(clock);
      const x=rootX + spread*t + t*(4.1+t)*ripple;
      const y=rootY+length*t;
      const w=thickness * Math.pow(Math.sin(Math.PI*t),.72) * (1-.35*t);
      const frill=(Math.sin(30*t+clock)+1)*.5;
      left.push(point([x-w*(.65+.55*frill),y-.65*w*frill]));
      right.push(point([x+w*(1.1-.5*frill),y+.45*w*frill]));
      if(j%2===0) vein.push(point([x,y]));
    }
    return path('M'+left.join('L')+'L'+right.reverse().join('L')+'Z','fill="'+color+'" stroke="'+sea.ink+'" stroke-width=".75"')+
      line('M'+vein.join('L'),sea.ivory,.7);
  }

  globalThis.SA_jelly = function SA_jelly(poseIndex) {
    const i=phase(poseIndex), [w,h,y]=pulse[i], clock=i*Math.PI/6;
    const parts=[];
    // Fine marginal tentacles are attached in reflected pairs under the bell.
    for(const offset of [-.89,-.68,-.42,.37,.65,.9]) {
      const x=w*offset, swing=Math.sin(clock-offset*2), counter=Math.cos(clock+offset);
      const endX=x+offset*4+swing*5;
      const endY=y+31+4*Math.sin(clock+offset*3);
      const d='M'+point([x,y-1])+'C'+point([x+4*offset,y+10])+' '+point([x-6*swing,y+12])+' '+point([x+3*counter,y+19])+
        'S'+point([endX+4*swing,endY-5])+' '+point([endX,endY]);
      parts.push(line(d,Math.abs(offset)>.8 ? sea.ice : sea.blue,Math.abs(offset)>.8 ? 1.1 : .85));
    }
    parts.push(oralArm(-w*.28,y-3,35,-5,clock+.9,4.2,sea.shade));
    parts.push(oralArm(w*.31,y-3,37,4,clock+3.3,4,sea.pink));
    parts.push(oralArm(-w*.11,y-2,41+1.5*Math.cos(clock),-2,clock+.15,4.5,sea.flesh));
    parts.push(oralArm(w*.11,y-3,37,3,clock+2.7,3.9,sea.pink));
    const at=(x,v)=>point([x*w,y+v*h]);
    const dome='M'+at(-1,0)+'C'+at(-.97,-.3)+' '+at(-.94,-.62)+' '+at(-.67,-.84)+
      'C'+at(-.43,-1.05)+' '+at(-.11,-1.06)+' '+at(.01,-1.04)+
      'C'+at(.53,-1.06)+' '+at(.87,-.78)+' '+at(.97,-.28)+'L'+at(1,0)+
      'Q'+at(.84,.15)+' '+at(.65,.02)+'Q'+at(.48,.17)+' '+at(.31,.04)+
      'Q'+at(.14,.19)+' '+at(0,.06)+'Q'+at(-.19,.18)+' '+at(-.34,.04)+
      'Q'+at(-.51,.16)+' '+at(-.67,.015)+'Q'+at(-.85,.13)+' '+at(-1,0)+'Z';
    parts.push(path(dome,'fill="'+sea.flesh+'" stroke="'+sea.ink+'" stroke-width="1.3"'));
    const under='M'+at(-1,0)+'Q'+at(-.56,-.26)+' '+at(0,-.16)+'Q'+at(.49,-.26)+' '+at(1,0)+
      'Q'+at(.84,.15)+' '+at(.65,.02)+'Q'+at(.48,.17)+' '+at(.31,.04)+'Q'+at(.14,.19)+' '+at(0,.06)+
      'Q'+at(-.19,.18)+' '+at(-.34,.04)+'Q'+at(-.51,.16)+' '+at(-.67,.015)+'Q'+at(-.85,.13)+' '+at(-1,0)+'Z';
    parts.push(path(under,'fill="'+sea.shade+'" stroke="'+sea.ink+'" stroke-width=".85"'));
    // Umbrella canals converge at the crown and divide the translucent lobes.
    for(const side of [-1,1]) {
      const s=(x,v)=>at(side*x,v);
      const rib='M'+s(.06,-.98)+'C'+s(.28,-.94)+' '+s(.58,-.75)+' '+s(.65,-.24);
      parts.push(line(rib,sea.shade,1.35));
      parts.push(line('M'+s(.22,-.95)+'Q'+s(.77,-.82)+' '+s(.87,-.18),sea.shade,.75));
      parts.push(line('M'+s(.08,-.93)+'Q'+s(.34,-.67)+' '+s(.34,-.23),sea.pink,.95));
      parts.push(line('M'+s(.12,-.85)+'Q'+s(.24,-.68)+' '+s(.25,-.53),sea.ivory,1.35));
      for(const fraction of [.22,.44,.71]) {
        parts.push(line('M'+s(fraction,-.14)+'q1.3,1.2 .7,2.5',sea.flesh,.85));
      }
    }
    for(const side of [-1,1]) {
      for(let j=0;j<5;j++) {
        const x=.39+j*.105, v=-.33+.04*Math.cos(j*1.3);
        parts.push('<circle cx="'+round(side*x*w)+'" cy="'+round(y+v*h)+'" r="'+(j%2 ? .38 : .55)+'" fill="'+sea.shade+'"/>');
      }
    }
    parts.push(line('M'+at(-.68,-.72)+'Q'+at(-.43,-1)+' '+at(-.09,-.97),sea.ivory,1.35));
    parts.push(line('M'+at(-.07,-.79)+'Q'+at(.04,-.88)+' '+at(.14,-.76),sea.ivory,1));
    return '<g stroke-linejoin="round" stroke-linecap="round">'+parts.join('')+'</g>';
  };
})();
