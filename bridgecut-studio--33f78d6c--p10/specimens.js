// Original bilateral moth, studio kettle and nautical target drawn for this project.
const Specimens = [
  {id:'moth', name:'夜航蛾', latin:'Nocturnal moth', draw(c){
    function path(d,ink=true) {c.fillStyle=ink?'black':'white';c.fill(new Path2D(d));}
    function line(d,w,ink=true){c.strokeStyle=ink?'black':'white';c.lineCap='round';c.lineWidth=w;c.stroke(new Path2D(d));}
    for(let side=0;side<2;side++){
      c.save(); if(side){c.translate(216,0);c.scale(-1,1);}
      path('M108 58 C96 48 84 40 67 33 C47 24 30 22 13 24 C19 35 19 47 25 58 C33 72 43 79 57 81 C46 86 39 99 42 107 C47 106 51 106 54 109 C58 115 62 116 67 113 C74 123 79 113 88 110 C90 119 85 129 79 134 C92 131 97 118 99 111 C104 100 108 86 110 76 Z');
      path('M22 29 Q47 30 74 44 Q48 35 24 36 Z',false);
      path('M25 43 Q56 41 83 55 Q54 47 28 51 Z',false);
      path('M33 60 Q47 54 61 56 Q47 61 38 65 Z',false);
      path('M44 71 Q52 64 62 61 Q54 69 49 74 Z',false);
      path('M65 68 Q75 50 92 64 Q81 82 65 68 Z',false);
      path('M71 68 Q77 61 84 63 Q80 73 71 68 Z');
      path('M84 43 Q95 48 100 57 Q94 54 90 54 Z',false);
      path('M56 84 Q78 84 94 74 Q82 90 54 91 Z',false);
      path('M49 99 Q67 97 83 90 Q68 103 46 105 Z',false);
      path('M67 108 Q85 96 98 82 Q92 99 77 108 Z',false);
      line('M107 53 Q104 32 90 21',1.8);
      for(let k=0;k<5;k++){
        let x=93+2.4*k,y=24+3.1*k;
        line('M'+x+' '+y+'q-6 0 -10 -3',1.25);
        line('M'+x+' '+y+'q0 -5 -4 -8',1.2);
      }
      c.restore();
    }
    path('M103 55 Q108 48 113 55 Q117 60 113 68 Q116 89 108 111 Q100 90 103 69 Q99 61 103 55 Z');
    for(let y=75;y<99;y+=7) line('M105 '+y+'q3 2 6 0',1.4,false);
  }},
  {id:'kettle',name:'春茶壶',latin:'Spring kettle',draw(c){
    const f=(d,col)=>{c.fillStyle=col;c.fill(new Path2D(d));};
    f('M43 64 Q23 44 13 52 Q11 59 28 79 Q35 88 50 88 Q59 111 92 118 L151 118 Q170 107 177 84 Q202 80 200 61 Q197 42 175 47 L161 55 Q142 46 123 47 L117 38 L125 34 Q126 27 115 27 Q102 27 105 34 L111 38 L105 46 Q85 45 69 53 Q52 54 43 64Z','black');
    f('M173 58 Q191 47 193 59 Q195 69 178 74 Z','white');
    f('M64 62 Q107 47 159 60 Q118 56 68 67Z','white');
    f('M62 80 Q94 89 123 74 Q147 63 165 72 Q146 68 124 83 Q92 102 62 84Z','white');
    f('M77 105 Q112 111 150 102 Q132 116 80 110Z','white');
    f('M115 85 Q116 74 138 69 Q135 84 115 85 Z','white');
    f('M113 87 Q109 75 91 74 Q96 87 113 87 Z','white');
  }},
  {id:'rose',name:'八向罗盘',latin:'Compass rose',draw(c){
    c.translate(108,72);
    const ring=(r,w)=>{c.beginPath();c.arc(0,0,r,0,2*Math.PI);c.lineWidth=w;c.strokeStyle='black';c.stroke();};
    ring(55,6);ring(42,2);
    for(let n=0;n<8;n++){
      c.save();c.rotate(n*Math.PI/4);
      c.fillStyle='black';c.fill(new Path2D('M0 -48 L9 -10 L0 0 L-8 -11 Z'));
      c.fillStyle='white';c.fill(new Path2D('M0 -39 L5 -12 L0 -6 Z'));
      c.restore();
    }
    c.beginPath();c.arc(0,0,8,0,2*Math.PI);c.fillStyle='black';c.fill();
    c.beginPath();c.arc(0,0,3,0,2*Math.PI);c.fillStyle='white';c.fill();
  }}
];
function fromSpecimen(item) {
  const canvas=document.createElement('canvas'), {W,H,inside}=BridgeGeometry;
  canvas.width=W;canvas.height=H;
  const c=canvas.getContext('2d',{willReadFrequently:true});
  c.fillStyle='white';c.fillRect(0,0,W,H);item.draw(c);
  const data=c.getImageData(0,0,W,H).data;
  return Uint8Array.from({length:W*H},(_,i)=>Number(data[4*i]<128 && inside(i%W,Math.floor(i/W))));
}
