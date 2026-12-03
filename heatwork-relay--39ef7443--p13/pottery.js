/* Hand-drawn relief-print silhouettes in a 160 × 160 design space. */
(() => {
  const pots = [
    {name:'潮纹双耳瓶',short:'潮纹瓶',clay:'#467b98',ink:'#142f50',light:'#f1ddb7',body:'M63 29 Q80 25 97 29 L96 37 L91 40 L91 55 Q94 61 107 67 Q128 77 122 102 Q120 120 104 138 L103 143 Q80 149 57 143 L56 138 Q34 113 37 89 Q38 76 51 68 Q66 60 69 55 L69 40 L63 37 Z',handles:['M64 58 C26 43 23 80 42 91','M96 58 C134 43 137 80 118 91'],motif:'waves'},
    {name:'麦穗高足盏',short:'麦穗盏',clay:'#e4af50',ink:'#744524',light:'#ffeac0',body:'M20 64 Q81 48 140 64 L138 72 Q131 101 111 111 Q95 119 87 121 L88 135 Q95 138 101 140 L101 145 Q81 149 59 145 L59 140 L72 135 L73 121 Q36 112 24 83 Z',motif:'leaves'},
    {name:'朱砂执壶',short:'朱砂壶',clay:'#cf7958',ink:'#6b3839',light:'#ffe2ad',body:'M64 34 Q75 30 87 34 L87 41 L84 46 L86 62 Q96 67 105 72 Q118 84 117 108 Q115 131 106 140 L104 145 Q79 149 55 144 L54 138 Q39 117 42 94 L44 89 Q32 80 22 63 L15 54 L29 54 Q40 68 53 70 Q64 65 68 60 L69 45 L64 41 Z',handles:['M93 67 C140 41 150 99 115 111'],motif:'arches'},
    {name:'苔绿梅瓶',short:'苔绿瓶',clay:'#7ba594',ink:'#284f50',light:'#f0e1b4',body:'M69 28 Q80 25 91 28 L91 34 L86 37 L87 50 Q89 55 103 59 Q120 65 119 82 Q118 98 102 119 Q94 134 97 144 Q80 147 63 144 Q66 134 58 119 Q39 91 41 77 Q43 64 57 59 Q71 55 73 50 L74 37 L69 34 Z',motif:'leaves'},
    {name:'霁蓝盖罐',short:'霁蓝罐',clay:'#7398b6',ink:'#2b456a',light:'#f2dfad',body:'M75 39 Q74 29 80 29 Q87 29 86 39 Q102 40 112 51 L113 57 L106 60 Q109 68 118 78 Q132 97 117 127 L108 142 Q80 149 52 142 L44 126 Q31 100 42 82 L54 61 L47 57 L48 51 Q58 42 75 39 Z',motif:'arches'},
    {name:'赭纹长颈尊',short:'赭纹尊',clay:'#bd8a63',ink:'#643f36',light:'#f6dfad',body:'M64 22 Q80 19 96 22 L93 30 L88 32 L89 61 Q90 76 105 84 Q120 93 119 109 Q119 127 106 136 L104 144 Q80 149 56 144 L54 136 Q39 125 41 107 Q42 91 58 82 Q70 73 71 61 L72 32 L67 30 Z',motif:'waves'}
  ];
  function draw(canvas, id) {
    const p = pots[id.charCodeAt(0)-65];
    const box = canvas.getBoundingClientRect();
    const dpi = Math.min(devicePixelRatio || 1,3);
    canvas.width = Math.max(1,Math.round(box.width*dpi));
    canvas.height = Math.max(1,Math.round(box.height*dpi));
    const g = canvas.getContext('2d');
    const s = Math.min(canvas.width,canvas.height)/160;
    g.translate((canvas.width-160*s)/2,(canvas.height-160*s)/2);
    g.scale(s,s);
    const trace = (d,color,w) => { g.strokeStyle=color; g.lineWidth=w; g.stroke(new Path2D(d)); };
    const fill = (d,color) => { g.fillStyle=color; g.fill(new Path2D(d)); };
    g.lineCap='round'; g.lineJoin='round';
    g.fillStyle='rgba(13,22,36,.35)';g.beginPath();g.ellipse(81,148,47,3,0,0,2*Math.PI);g.fill();
    for (const h of p.handles||[]) {trace(h,p.ink,10);trace(h,p.clay,6);trace(h,p.light,1.35);}
    const path=new Path2D(p.body);
    g.fillStyle=p.clay;g.fill(path);
    g.save();g.clip(path);
    fill('M12 16 Q60 49 51 72 Q46 113 66 149 L20 151 Z','rgba(255,238,185,.27)');
    fill('M93 12 Q103 60 105 84 Q116 112 92 148 L146 152 L150 12 Z','rgba(28,29,39,.20)');
    for(let i=0;i<1750;i++){
      const x=(i*119.4317)%160, y=(i*i*3.71+i*.148)%160;
      g.fillStyle=i%3?'rgba(255,242,206,.22)':'rgba(40,28,28,.15)';
      g.fillRect(x,y,.58+(i%4)*.24,.6);
    }
    const base=p.motif==='leaves'?78:83;
    for (const dy of [-5,-2,25,28]) {
      trace('M8 '+(base+dy-5)+' Q80 '+(base+dy+7)+' 152 '+(base+dy-5),p.ink,1.9);
    }
    if(p.motif==='waves'){
      for(let row=0;row<2;row++) for(let j=-1;j<9;j++){
        const x=j*18+row*9,y=base+13+row*9;
        for(const r of [8,5,2]) trace('M'+(x-r)+' '+y+' Q'+x+' '+(y-r*2)+' '+(x+r)+' '+y,p.light,1.7);
      }
    }else if(p.motif==='arches'){
      for(let x=16;x<145;x+=14){
        trace('M'+x+' '+(base+23)+' V'+(base+7)+' Q'+(x+7)+' '+(base-4)+' '+(x+14)+' '+(base+7)+' V'+(base+23),p.light,1.6);
        g.fillStyle=p.ink;g.beginPath();g.arc(x+7,base+14,2.3,0,Math.PI*2);g.fill();
      }
    }else{
      for(let x=9;x<151;x+=15){
        trace('M'+x+' '+(base+22)+' l8 -18',p.ink,1.5);
        fill('M'+(x+4)+' '+(base+13)+' q-9 -2 -7 -10 q7 3 7 10 M'+(x+5)+' '+(base+13)+' q2 -10 11 -10 q-2 8 -11 10',p.light);
      }
    }
    for(const y of [35,39,57,63,132,139,143]) trace('M15 '+(y-5)+' Q80 '+(y+7)+' 145 '+(y-5),p.ink,1.75);
    g.restore();g.lineWidth=1.9;g.strokeStyle=p.ink;g.stroke(path);
  }
  globalThis.Pottery={pots,draw};
})();
