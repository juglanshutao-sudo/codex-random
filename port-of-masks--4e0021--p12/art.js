/* Original cut-paper shapes and relief marks for the Tide Table Procession. */
(function (scope) {
  'use strict';
  const M=scope.PortModel || require('./model.js');
  const ink='#162f32', red='#ac422e', sea='#26746e', cream='#f6edd8', gold='#d5a44b';
  const p=(d,fill=ink)=>'<path d="'+d+'" fill="'+fill+'"/>';
  const l=(d,c=ink,w=2)=>'<path d="'+d+'" fill="none" stroke="'+c+'" stroke-width="'+w+'" stroke-linecap="round" stroke-linejoin="round"/>';
  const dot=(x,y,r,c=ink)=>'<circle cx="'+x+'" cy="'+y+'" r="'+r+'" fill="'+c+'"/>';
  const seq=(n,fn)=>Array.from({length:n},(_,i)=>fn(i)).join('');
  const eye=(x,y)=>dot(x,y,9,cream)+dot(x+1,y,5,ink)+dot(x+2,y-1,1.5,cream);
  const ripples=(x,y)=>l('M'+x+' '+y+'q7 -4 14 0t14 0m-22 5q6 -2 12 0',sea,1.4);
  const feathers=(x,y,n)=>seq(n,i=>l('M'+(x-i*4)+' '+(y+i*4)+'q10 6 26 4',cream,1.7));
  const star=(x,y,r,c)=>p('M'+x+' '+(y-r)+'q0 '+r+' '+r+' '+r+'q-'+r+' 0 -'+r+' '+r+'q0 -'+r+' -'+r+' -'+r+'q'+r+' 0 '+r+' -'+r+'z',c);
  const titles=[['Tern caller','Crab oracle','Fresnel fox'],['Bell coat','Casting net','Glasshouse'],['Wading stilts','Mooring boots','Lantern skiff']];
  const moments=[
    {name:'The Dawn Crier',time:'05.10',score:'Before the boats move, ring once for water, twice for wings.'},
    {name:'The Net Mender',time:'12.40',score:'Walk the quay backwards. Count each gap that lets the sea through.'},
    {name:'The Last Lamplighter',time:'20.15',score:'When the windows go dark, carry the last square of light out to sea.'}
  ];
  function heads(b){
    if(b===0) return dot(112,76,40,gold)+l('M70 96q23 10 52 1M76 102q19 6 34 3',red,1.5)+
      p('M148 136C129 126 112 110 109 88L84 91 106 77 79 77 116 60 91 61 133 40 114 38 159 23Q181 8 206 19L230 34Q239 43 251 46L289 59 247 66C228 69 222 83 218 102L207 135 180 146Z')+
      p('M194 34Q218 31 229 46L251 47 273 57 242 58Q218 58 205 75L178 102 146 99 169 66Z',cream)+
      p('M230 46 292 58 245 55Z',red)+p('M213 116l-8 21 -39 8 -22 -14 22 -1 12 -5 10 -14Z',sea)+
      p('M133 66q27 -29 59 -38 -21 13 -36 31Z',sea)+eye(217,46)+
      feathers(157,63,6)+l('M178 108q21 -12 32 -35M183 114q17 -9 26 -24',cream,2)+
      seq(7,i=>l('M'+(140+i*5)+' '+(42-i*2)+'l10 -8',cream,1.5))+ripples(58,118)+star(267,29,7,red);
    if(b===1) return dot(216,52,31,gold)+
      p('M126 137 112 117Q89 99 88 82L65 69 48 41 63 51 81 56 67 32 59 19Q85 24 98 53L102 74 123 84 136 62 152 47 156 18 169 36 179 49 194 44 211 30 210 53 230 66 245 84 259 72 265 49 280 35 300 28 291 46 276 64 296 54 308 39Q310 68 286 83L263 93 248 113 229 128 218 141Z',red)+
      p('M110 88 143 71 152 60 179 57 209 62 236 84 247 99 212 100 197 119 171 127 144 106Z')+
      p('M126 89 153 78 167 88 148 98Z',cream)+p('M192 86 210 76 231 85 209 95Z',cream)+dot(150,88,4)+dot(208,86,4)+
      p('M163 112 182 93 193 108 182 126Z',gold)+l('M110 81 97 72 93 56M252 82l16 -14 5 -16',cream,2.6)+
      seq(7,i=>l('M'+(141+i*6)+' 129l7 8',cream,1.8))+seq(4,i=>l('M'+(137+i*11)+' 67l5 -4',gold,2))+
      star(76,108,6,sea)+ripples(273,112);
    return dot(178,66,53,gold)+
      p('M130 137 123 111 112 78 105 30 122 43 149 56 168 43 182 36 199 39 222 52 246 23 249 60 240 87 231 103 227 125 205 145Z')+
      p('M115 42 137 61 123 73Z',red)+p('M241 37 238 66 226 60Z',red)+
      p('M127 77 156 59 180 51 203 56 232 72 221 92 202 108 180 132 157 108 136 94Z',red)+
      p('M131 77 163 75 178 89 165 96 144 89Z',cream)+p('M186 87 202 70 231 73 215 85 198 94Z',cream)+
      dot(158,83,4)+dot(207,80,4)+p('M170 111 190 108 181 120Z')+
      seq(6,i=>l('M'+(145+i*2)+' '+(65-i*2)+'q30 -18 67 -2',gold,1.2))+
      seq(4,i=>l('M'+(141+i*4)+' '+(100+i*4)+'l8 2',cream,1.2))+star(78,72,10,sea)+star(269,100,5,red);
  }
  function torsos(b){
    if(b===0) return p('M145 21 161 17 199 17 214 22 237 31 257 58 269 94 254 98 231 74 221 71 231 127Q178 150 127 128L136 72 119 90 96 95 90 83 111 47 128 30Z')+
      p('M143 27q31 20 69 -1l-8 26 -26 15 -29 -13Z',red)+
      p('M107 74l15 -23 10 -9 -14 33 -17 11Z',sea)+p('M235 44l13 13 10 22 -9 -4Z',sea)+
      p('M162 74q0 -14 15 -17 15 1 18 17l7 16 -45 1Z',gold)+dot(180,93,4,gold)+
      seq(9,i=>l('M'+(135+i*10)+' '+(117+Math.sin(i)*2)+'l-2 9',cream,2.3))+
      l('M142 101q38 16 78 -3M137 109q47 17 86 -3',sea,2.5)+
      l('M95 99l-6 12 8 -5 2 4 8 -15M257 100l5 9 4 -3 7 1 -8 -10',red,3)+ripples(66,63);
    if(b===1) return p('M144 22Q179 11 216 24L243 38 256 57 233 66 220 60 215 91 229 128Q186 145 140 129L139 78 121 72 95 82 81 72 110 53 125 29Z',sea)+
      p('M147 23 179 40 210 24 206 42 181 58 153 46Z',cream)+
      p('M112 49 81 67 72 66 59 79 81 78 92 76 118 65Z',red)+
      p('M241 42 266 49 279 44 288 49 279 60 262 64 244 59Z',red)+
      p('M139 62l65 -22 20 13 -7 55 -12 21 -48 -2Z')+
      seq(7,i=>l('M'+(145+i*8)+' '+(63-i*2)+'l'+(16-i)+' '+(61+i),cream,1.5))+
      seq(7,i=>l('M'+(146+i)+' '+(68+i*8)+'l'+(67-i*2)+' -19',cream,1.5))+
      seq(6,i=>dot(154+i*10,129+Math.sin(i)*2,2.2,gold))+ripples(245,107);
    return p('M145 22 163 14 200 16 215 22 242 36 266 66 258 78 240 70 222 56 220 87 238 129 208 136 151 134 123 128 140 82 137 61 120 74 98 70 113 48Z')+
      p('M150 24 179 39 211 23 205 39 177 50 153 40Z',red)+
      p('M153 53 171 48 188 50 203 55 203 90 180 108 153 95Z',gold)+
      p('M176 55 182 54 182 98 176 100Z')+l('M155 75l46 -3',ink,4)+
      p('M159 58 169 54 162 68 156 70Z',cream)+p('M187 80 197 78 187 93Z',cream)+
      l('M137 111q40 15 89 -1M134 119q48 15 97 0',sea,3)+
      seq(6,i=>l('M'+(138+i*4)+' '+(42+i*2)+'l-9 9',cream,1.4))+star(263,90,6,red);
  }
  function legs(b,above){
    const [a,z]=above;
    if(b===0) return p('M'+(a-3)+' -2Q'+(a-11)+' 17 127 36L132 54 118 79 108 128 113 132 132 85 151 54 166 25Q'+(a+12)+' 9 '+(a+3)+' -2Z')+
      p('M'+(z-3)+' -2Q210 13 198 28L213 61 237 78 249 115 254 112 249 71 231 47 224 18 '+(z+3)+' -2Z')+
      p('M108 122l7 2 -6 13 -19 7 -18 -1 23 -9Z',red)+p('M249 108l6 -1 5 12 16 4 16 8 -25 -2 -14 -3Z',red)+
      l('M128 40l15 5M125 47l14 5M207 36l14 -6M210 43l15 -6',cream,2.7)+ripples(78,149)+ripples(241,141);
    if(b===1)return p('M'+(a-3)+' -2 119 26 124 60 116 88 143 91 161 54 174 28 '+(a+3)+' -2Z',sea)+
      p('M'+(z-3)+' -2 187 29 203 58 202 89 230 86 239 49 236 23 '+(z+3)+' -2Z',sea)+
      p('M116 75 152 80 146 111 137 130 114 134 76 132 72 124 82 114 108 110Z')+
      p('M200 77 234 73 239 107 261 113 278 124 269 132 208 130 202 113Z')+
      l('M117 87l26 5m-30 5 25 5m66 -14 23 -4m-21 15 22 -5',gold,3)+
      l('M77 126q36 4 62 -3M210 125l58 2',cream,2)+ripples(61,143)+ripples(257,145);
    return p('M'+(a-3)+' -2Q148 24 136 48L130 89 149 96 158 55 168 30 '+(a+3)+' -2Z',red)+
      p('M'+(z-3)+' -2 195 24 204 51 216 82 233 76 224 45 220 27 '+(z+3)+' -2Z')+
      p('M61 71q64 28 122 17 59 -7 113 -31l-17 29 -29 23q-52 26 -111 18 -45 -7 -65 -36Z',sea)+
      p('M59 69q96 38 180 9l60 -23 -9 12q-85 42 -151 31 -51 -4 -77 -18Z')+
      seq(13,i=>l('M'+(95+i*12)+' '+(96+Math.sin(i/3)*12)+'l10 4',cream,2.3))+
      ripples(65,129)+ripples(118,142)+ripples(240,133)+star(267,44,7,gold);
  }
  function neck(a,b,y,endY){
    const [left,right]=a, [endL,endR]=b, mid=(y+endY)/2;
    return p('M'+left+' '+y+'Q'+left+' '+mid+' '+endL+' '+endY+'L'+endR+' '+endY+'Q'+right+' '+mid+' '+right+' '+y+'Z')+
      seq(5,i=>{const fraction=(i+1)/6; return l('M'+(left+(right-left)*fraction)+' '+(y+(endY-y)*0.17)+'l'+((endL-left)*0.35)+' '+((endY-y)*0.42),sea,2.1);});
  }
  function seamMarks(pair,y){
    return pair.map(x=>l('M'+x+' '+(y===0?-1:149)+'v12',ink,5)).join('');
  }
  function bodyJoin(pair){
    return pair.map((x,i)=>p('M'+(i?202:136)+' 124q12 0 19 2L'+(x+3)+' 161h-6Z')).join('');
  }
  function marks(strokes){
    return strokes.map(st=>{
      const [first,...rest]=st.points;
      if(!rest.length) return dot(...first,M.SIZES[st.width]/2,M.COLORS[st.ink]);
      return l('M'+first.join(' ')+' '+rest.map(xy=>'L'+xy.join(' ')).join(' '),M.COLORS[st.ink],M.SIZES[st.width]);
    }).join('');
  }
  function band(index,panel,above,id){
    const below=M.SEAMS[panel.seam], b=panel.block;
    let cut='';
    if(b>=0){
      if(index===0)cut=neck([146,213],below,126,162)+heads(b);
      if(index===1)cut=neck(above,[145,215],-2,26)+bodyJoin(below)+torsos(b);
      if(index===2)cut=legs(b,above);
    } else {
      if(above)cut+=seamMarks(above,0);
      if(index<2)cut+=seamMarks(below,160);
    }
    return '<defs><clipPath id="'+id+'"><rect width="360" height="160"/></clipPath></defs><g clip-path="url(#'+id+')"><g data-plate="'+b+'">'+cut+'</g><g data-marks="true">'+marks(panel.strokes)+'</g></g>';
  }
  function figure(s,id){
    return s.panels.map((pan,i)=>'<g transform="translate(0 '+(i*160)+')">'+band(i,pan,i?M.SEAMS[s.panels[i-1].seam]:null,id+i)+'</g>').join('');
  }
  const escape=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&apos;'}[c]));
  const txt=(x,y,size,content,options='')=>'<text x="'+x+'" y="'+y+'" font-size="'+size+'" '+options+'>'+escape(content)+'</text>';
  function demo(i){
    const s=M.fresh(); s.name=moments[i].name; s.stage='revealed'; s.index=2;
    s.panels=s.panels.map((_,j)=>({...M.blankPanel(i), seam:j<2?[0,1,3][i]:0}));
    return s;
  }
  function print(s,procession=false,workshop=null){
    const group=Boolean(procession || workshop);
    const docs=workshop || (procession?moments.map((_,i)=>demo(i)):[s]);
    if(!docs.length || docs.length>3)throw Error('A broadside needs one to three drawings.');
    const W=group?docs.length*360+40:420,H=group?648:594;
    const title=workshop?'The Workshop Procession':(procession?'The Tide Table Procession':s.name);
    const mono='font-family="monospace" letter-spacing="1.4"';
    let content='<title>'+escape(title)+'</title><rect width="100%" height="100%" fill="'+cream+'"/><g fill="'+ink+'" font-family="Georgia,serif">';
    content+=txt(24,26,10,'PORT OF MASKS   /   HARBOUR PRINT ROOM',mono)+l('M24 36H'+(W-24),ink,1.4);
    if(group)content+=txt(24,78,docs.length===1?27:37,title);
    docs.forEach((d,i)=>{
      const x=group?20+i*360:30,y=group?94:46;
      content+='<g transform="translate('+x+' '+y+')">'+figure(d,'proof'+i+'f')+'</g>';
      const fitted=[...d.name].length>16?' textLength="335" lengthAdjust="spacingAndGlyphs"':'';
      content+=txt(x+180,y+501,group?22:23,d.name,'text-anchor="middle"'+fitted);
      if(group)content+=txt(x+180,y+523,10,workshop?'PLACE '+(i+1)+'  /  '+docs.length:moments[i].time+'  /  QUAYSIDE','text-anchor="middle" '+mono);
    });
    const imprint=workshop?'WORKSHOP EDITION   /   HARBOUR PROCESSION':procession?'TIDE TABLE   /   ORIGINAL PROCESSION':'THREE HANDS   /   ONE SHEET';
    content+=l('M24 '+(H-29)+'H'+(W-24),ink,1.2)+txt(24,H-12,9,imprint,mono)+'</g>';
    const scale=group?Math.min(297/W,210/H):0.5;
    return '<svg xmlns="http://www.w3.org/2000/svg" width="'+Number((W*scale).toFixed(2))+'mm" height="'+Number((H*scale).toFixed(2))+'mm" viewBox="0 0 '+W+' '+H+'">'+content+'</svg>';
  }
  const api={ink,red,sea,cream,titles,moments,band,marks,figure,escape,print,demo};
  if(typeof module==='object' && module.exports)module.exports=api; else scope.PortArt=api;
})(globalThis);
