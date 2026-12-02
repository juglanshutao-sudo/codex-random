// Original tabletop pen illustrations. Path coordinates use local design units.
function stroke(c,path,color,width=1) {
  c.strokeStyle=color;c.lineWidth=width;c.stroke(new Path2D(path));
}
function fill(c,path,color) {
  c.fillStyle=color;c.fill(new Path2D(path));
}
function oval(c,x,y,rx,ry,color,solid=false,rotation=0) {
  c.beginPath();c.ellipse(x,y,rx,ry,rotation,0,2*Math.PI);
  if(solid){c.fillStyle=color;c.fill();} else {c.strokeStyle=color;c.stroke();}
}
export function drawStill(canvas) {
  const c=canvas.getContext('2d');c.scale(2,2);c.lineCap='round';c.lineJoin='round';
  const gold='#cfb677',bright='#f1d99a',shade='#a08d59',leaf='#a8b48c',dark='#375a43';
  const line=(p,color=gold,w=1)=>stroke(c,p,color,w);
  // Floral stems arch over the folded correspondence.
  line('M120 104 Q124 68 112 33 M122 103 Q143 77 158 49 M121 98 Q106 69 84 58 M123 102 Q133 58 144 25 M121 99 Q113 79 99 76',leaf,1.5);
  for(const [x,y,a] of [[117,56,.8],[117,65,-1.1],[111,76,.65],[107,68,-1],[131,65,-.8],[135,55,.7],[142,72,.6],[146,62,-1],[99,67,.7],[101,77,-1],[140,40,-.7],[112,42,.5]]){
    c.save();c.translate(x,y);c.rotate(a);
    fill(c,'M0 0 Q-10 -5 -9 -16 Q0 -13 0 0',leaf);line('M-1 -2 L-8 -13',dark,.65);c.restore();
  }
  function flower(x,y,r,shade1,shade2) {
    c.save();c.translate(x,y);
    for(let layer=0;layer<2;layer++) for(let j=0;j<7;j++){
      c.save();c.rotate(j*Math.PI*2/7+layer*.46);
      const rr=r*(layer?.61:1);oval(c,0,-rr*.57,rr*.41,rr*.64,shade1,true,.18);
      c.lineWidth=.75;oval(c,0,-rr*.57,rr*.41,rr*.64,shade2,false,.18);
      c.restore();
    }
    oval(c,0,0,r*.24,r*.24,bright,true);c.restore();
  }
  flower(112,31,12,'#c29b78','#715d45');flower(145,22,8,'#dabe81','#7c764f');flower(159,47,8,'#bb9273','#725f43');flower(83,56,6,'#c5ae71','#6f7452');
  // A fluted bud vase and two differently tilted coupe glasses.
  fill(c,'M113 81 L132 81 Q131 87 135 96 Q138 113 123 115 Q109 114 109 101 Z','#6d8a64');
  line('M113 81 Q121 85 132 81 M113 82 Q115 88 111 96 Q104 113 122 115 Q139 112 134 96 Q130 87 132 81Z',bright,1.3);
  for(let d=0;d<6;d++)line('M'+(115+d*2.5)+' 85 Q'+(111+d*4.8)+' 102 '+(115+d*3)+' 111',gold,.8);
  function coupe(x,y,k,tilt) {
    c.save();c.translate(x,y);c.scale(k,k);c.rotate(tilt);
    fill(c,'M-18 1 Q0 7 18 1 Q10 15 0 17 Q-11 15 -18 1','#66836a');
    line('M-23 -3 Q0 3 23 -3 Q19 13 2 18 L1 36 Q3 40 9 40 Q12 42 0 42 Q-11 42 -9 40 Q-2 39 -1 36 L-2 18 Q-19 14 -23 -3Z',gold,1.2);
    oval(c,0,-3,23,3,gold);line('M-18 3 Q0 8 18 3 M-15 4 Q-11 10 -7 12',bright,.8);c.restore();
  }
  coupe(72,78,.89,-.13);coupe(173,84,.71,.16);
  // Two envelopes with a burgundy wax seal.
  fill(c,'M83 110 L116 117 L103 126 L70 116 Z','#b6a375');
  fill(c,'M82 106 L112 112 L97 124 L66 117Z','#e2c89a');
  line('M66 117 L82 106 L112 112 L97 124Z M67 117 L88 115 L111 112 M81 107 L88 115 L98 124','#6c654a',.9);
  oval(c,88,115,2.8,1.8,'#915454',true);
  for(const [x,y,l] of [[47,120,15],[116,118,18],[124,122,31],[151,120,9],[61,125,16],[98,129,27],[158,116,19]])line('M'+x+' '+y+' q'+l/2+' -1 '+l+' 0',shade,.7);
}
export function portrait(canvas,id) {
  const c=canvas.getContext('2d');c.scale(2,2);c.lineJoin='round';c.lineCap='round';
  const ink=['#5d5441','#79433e','#41594f','#5e4c66','#765239','#405a61'][id];
  const paper=['#d2c6a7','#e5c9ad','#cbd5ba','#d8c6cb','#e3c99f','#c5d1c4'][id];
  oval(c,21,26,19,23,paper,true);
  c.save();c.beginPath();c.ellipse(21,26,18,22,0,0,Math.PI*2);c.clip();
  const draw=p=>stroke(c,p,ink,1.25);
  const f=p=>fill(c,p,ink);
  const cuts=[
    'M10 23 Q7 18 12 13 Q6 5 13 4 Q19 0 24 9 Q35 12 32 23 L29 20 Q26 12 20 14 L13 22Z',
    'M8 31 Q4 12 16 9 Q25 5 31 13 Q35 22 31 34 L27 31 Q30 22 26 14 Q21 19 14 17 Q13 23 12 33Z',
    'M11 22 L10 14 Q12 8 16 11 Q16 5 21 9 Q24 6 27 10 Q33 9 32 16 L30 23 L27 17 Q19 19 14 16 L13 23Z',
    'M9 31 Q6 24 8 17 Q8 9 18 8 Q30 4 34 17 L34 32 L28 34 L28 16 Q23 20 16 16 L13 16 L13 33Z',
    'M10 24 Q7 15 12 9 Q20 5 28 11 Q33 13 31 22 L28 20 L26 15 Q18 19 14 17 L13 24Z',
    'M10 22 Q8 16 13 11 Q15 5 20 8 Q27 3 31 11 Q35 12 31 21 L28 23 L26 16 Q21 20 14 16 L12 23Z'
  ];
  f('M-1 55 Q2 39 16 36 L25 36 Q40 39 43 55Z');
  fill(c,'M17 30 L17 35 L13 37 L21 44 L29 37 L25 35 L25 29Z',paper);
  draw('M17 28 L17 34 L14 37 L21 43 L28 37 L25 34 L25 28');
  fill(c,'M11 19 Q10 10 22 10 Q32 10 31 22 L29 28 Q27 34 21 34 Q14 34 12 25Z',paper);
  draw('M11 19 Q10 10 22 10 Q32 10 31 22 L29 28 Q27 34 21 34 Q14 34 12 25');
  f(cuts[id]);draw('M15 22 Q17 20 19 22 M24 22 Q26 20 28 22 M21 22 L20 26 L22 26 M19 29 Q22 30 24 28');
  if(id===0||id===2){oval(c,17,22,4,2.7,ink);oval(c,26,22,4,2.7,ink);draw('M21 21.8 L22 21.8');}
  if(id===4){f('M16 27 Q20 24 22 26 Q25 24 28 27 Q24 29 21 27 Q19 29 16 27');}
  if(id===1||id===3) {oval(c,12,27,1.4,1.9,'#886c36',true);oval(c,30,27,1.4,1.9,'#886c36',true);}
  c.restore();c.lineWidth=.8;oval(c,21,26,19,23,ink);
}
