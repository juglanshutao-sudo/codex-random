// Original field-guide drawings in a 110 × 55 specimen box.
const ink='#213a35', feather='#f4ecce', umber='#b47946';
export function drawBird(canvas, kind) {
  const g=canvas.getContext('2d');
  canvas.width=220; canvas.height=110; g.scale(2,2);
  const shape=(s, color, edge=false)=>{
    const p=new Path2D(s); g.fillStyle=color; g.fill(p);
    if(edge){g.strokeStyle=ink;g.lineWidth=.8;g.stroke(p);}
  };
  const line=(s,color=ink,width=1.1)=>{
    g.strokeStyle=color;g.lineWidth=width;g.lineCap='round';g.lineJoin='round';g.stroke(new Path2D(s));
  };
  if(kind===2){
    shape('M10 34 Q14 32 22 34 Q40 26 53 27 Q62 27 66 29 Q72 29 70 23 Q64 20 65 15 Q65 9 73 8 Q84 7 86 15 L94 18 L84 20 Q83 23 84 27 Q86 35 76 40 Q63 46 41 44 Q24 44 19 39 Z',feather,true);
    shape('M65 15 Q62 9 73 8 Q83 7 85 15 L81 21 Q75 21 70 24 Q70 19 65 18Z',umber);
    shape('M68 17 Q75 12 86 14 L84 18 Q77 16 72 22Z','#294f45');
    shape('M10 34 L32 33 Q52 24 64 30 Q57 37 28 39Z','#66786b',true);
    shape('M23 36 Q45 29 60 30 L49 34Z',ink);
    line('M13 46 Q29 45 38 46 M43 48 Q66 49 79 46 M82 43 L92 42','#71928b');
  } else {
    let tall=kind===1;
    if(tall)g.translate(0,-4);
    const foot=tall?54:50;
    line('M48 34 L46 42 L40 '+foot+' L34 '+(foot+1)+' M54 34 L55 41 L54 '+foot+' L62 '+foot,tall?'#ac6044':'#4a5040',1.8);
    shape('M9 31 L21 30 Q39 19 57 22 Q66 22 68 16 Q67 12 71 9 Q80 4 86 12 L104 14 L85 15 Q82 18 81 21 Q79 27 72 32 Q62 42 44 39 Q29 39 21 34Z',feather,true);
    shape('M11 31 Q35 20 47 21 Q60 19 66 23 Q64 29 49 31 L21 34Z',tall?'#303f39':'#846e55',true);
    if(!tall)for(let i=0;i<7;i++)line('M'+(24+i*4)+' 30 q4 -4 9 -5',feather,.7);
    shape('M68 14 Q69 8 76 8 Q81 7 85 12 L82 13 Q76 10 70 15Z',ink);
    shape('M84 12 L107 14 L84 15Z',ink);
    line('M19 32 Q39 30 52 27 M31 34 Q51 32 59 28',tall?'#798079':'#493f35',.8);
    line('M24 51 L34 50 M69 48 L77 48','#97a691',.7);
  }
  g.beginPath();g.arc(kind===2?80:80,kind===1?8:kind===2?13:12,.95,0,Math.PI*2);g.fillStyle=ink;g.fill();
}
