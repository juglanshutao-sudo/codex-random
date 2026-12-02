// Six original two-block landscape plates. Coordinates are in the print's own space.
const PLATES = [
  null, ['潮汐','Tidal basin'], ['矿脉','Mineral seam'], ['苇荡','Reed bed'],
  ['山口','Mountain pass'], ['群岛','Archipelago'], ['日轮','Solar disc']
];
function landscape(id) {
  const ink='#242923', red='#b9432b', paper='#f5eddd', pale='#d8ccb4';
  const shape=(d, fill, stroke='none', width=1)=>`<path d="${d}" fill="${fill}" stroke="${stroke}" stroke-width="${width}" stroke-linecap="round" stroke-linejoin="round"/>`;
  const line=(d,color=ink,width=1)=>shape(d,'none',color,width);
  const circle=(x,y,r,color)=>`<circle cx="${x}" cy="${y}" r="${r}" fill="${color}"/>`;
  let seed=id*9049;
  const rand=()=>{seed=(seed*16807)%2147483647;return seed/2147483647;};
  const sea=(y,n,amp,period,c,thick,phase=0)=>{
    let out='';
    for(let i=0;i<n;i++){
      let d='';
      for(let x=-4;x<=245;x+=3){
        const dy=amp*Math.sin(x/period+i*.4+phase)+amp*.35*Math.sin(x/(period*.37)+phase+i*.22);
        d+=(d?'L':'M')+x+' '+(y+i*4+dy+rand()*.7).toFixed(1);
      }
      out+=line(d,c,thick);
    }
    return out;
  };
  let art='';
  if(id===1) {
    art=circle(169,38,22,red)+sea(73,19,2.5,19,red,1)+shape('M-10 114 Q38 117 65 85 Q99 31 122 65 Q137 85 113 86 Q124 74 116 72 Q106 74 103 90 Q93 140 47 151 H-10Z',ink)
       +shape('M-9 125 Q42 120 64 96 Q89 59 103 60 Q80 81 73 97 Q47 132 -9 135Z',paper)
       +shape('M104 73 Q113 59 123 70 Q128 77 123 82 Q122 69 115 70Z',paper)+sea(122,8,4,23,ink,2,2);
    for(let i=0;i<65;i++){const x=98+rand()*36,y=55+rand()*17;art+=circle(x,y,rand()*1.05,paper);}
  }
  if(id===2) {
    art=circle(201,24,14,red);
    const edge=(x,j)=>66+Math.sin(x/37+j*.12)*12+Math.sin(x/16+j*.09)*5+j*5-Math.abs(130-x)*.18;
    for(let j=0;j<24;j++) {
      let d='';
      for(let x=-4;x<=244;x+=4)d+=(d?'L':'M')+x+' '+(edge(x,j)+rand()*2).toFixed(1);
      art+=line(d,[ink,ink,paper,red,red,pale][j%6],j%6===0?5:4);
    }
    art+=shape('M72 146 L91 111 114 97 120 75 130 62 122 86 128 87 111 106 101 107 90 145Z',paper);
  }
  if(id===3){
    art=circle(148,49,26,red)+sea(105,12,2,27,pale,1.3)
      +shape('M-5 122 Q53 102 94 120 Q147 137 184 120 Q218 106 248 118 V151 H-5Z',ink);
    for(let i=0;i<85;i++){
      const x=rand()*267-12,base=119+rand()*23;
      const h=(25+rand()*65)*(.48+Math.abs(x-148)/153);
      const dx=9+rand()*14, tip=x+dx;
      art+=line(`M${x} ${base} Q${x+3} ${base-h*.62} ${tip} ${base-h}`,i%7?ink:red,1);
      art+=shape(`M${tip-2} ${base-h+8} q-2 -9 8 -16 q-1 10 -8 16Z`,i%7?ink:red);
    }
    art+=line('M91 42 q5 -3 8 2 q3 -5 7 -5 M112 32 q4 -2 6 2 q3 -5 6 -5',ink,1.1);
  }
  if(id===4){
    art=circle(157,49,29,red)+shape('M-4 122 L63 41 91 76 110 64 162 124 196 88 245 131 V150 H-4Z',ink)
      +shape('M33 82 L63 41 79 61 70 57 68 65 64 53 59 65 56 61Z',paper)
      +shape('M70 149 L110 64 132 89 118 82 121 93 114 86 109 96 105 90Z',pale)
      +shape('M-4 120 Q48 96 95 115 Q139 130 182 110 Q222 95 246 102 V150 H-4Z',red)+sea(125,6,4,24,paper,1.1);
    for(let i=0;i<58;i++){const x=rand()*80+12,y=107-rand()*13;if(y>118-x*.7)art+=line(`M${x} ${y} l${3+rand()*3} -${5+rand()*7}`,pale,.7);}
  }
  if(id===5){
    art=circle(56,31,17,red)+sea(82,19,1.2,25,ink,.65);
    for(const [x,y,s,c] of [[150,79,.7,red],[72,91,.6,ink],[222,105,1,red],[35,124,1.5,ink],[142,121,.8,ink]]){
      art+=`<g transform="translate(${x} ${y}) scale(${s})">`+shape('M-53 0 Q-37 -2 -30 -7 Q-22 -19 -15 -16 Q-8 -16 -3 -24 Q7 -32 20 -12 Q25 -9 31 -10 Q42 -2 54 0Z',c)
        +line('M-31 -3 q12 -3 18 -11 M3 -19 q4 -4 9 -1',paper,1.1)+line('M-53 3 Q-12 5 52 2',c,.9)+'</g>';
    }
  }
  if(id===6){
    art=circle(119,65,49,red);
    for(let i=0;i<48;i++){const a=(i/48)*Math.PI*2,l=52+rand()*3;art+=line(`M${119+Math.cos(a)*l} ${65+Math.sin(a)*l} l${Math.cos(a)*(4+rand()*7)} ${Math.sin(a)*(4+rand()*7)}`,red,.7);}
    art+=shape('M-3 110 Q47 94 78 110 Q109 118 139 106 Q182 83 245 98 V151 H-3Z',ink)+sea(119,8,4,22,paper,.8);
    for(let i=0;i<32;i++){const x=rand()*68+84,y=rand()*50+40;if((x-119)**2+(y-65)**2<2116)art+=line(`M${x} ${y} l${2+rand()*9} -.4`,paper,.65);}
  }
  let grain='';
  for(let i=0;i<240;i++){const x=rand()*240,y=rand()*145;grain+=line(`M${x.toFixed(1)} ${y.toFixed(1)} l${(.3+rand()*1.1).toFixed(1)} -.2`,i%3===0?ink:paper,.45);}
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 240 145" role="img" aria-label="${PLATES[id][0]}双色版画" preserveAspectRatio="xMidYMid slice"><rect width="240" height="145" fill="${paper}"/>${art}<g opacity=".47">${grain}</g></svg>`;
}
