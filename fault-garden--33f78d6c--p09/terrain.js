/* Original vector plate. Each symbol is built from small geometric primitives. */
const Terrain = (() => {
  const line=(d,color,width=1,extra='')=>`<path d="${d}" fill="none" stroke="${color}" stroke-width="${width}" stroke-linecap="round" stroke-linejoin="round" ${extra}/>`;
  const poly=(p,fill,stroke='none',sw=1)=>`<polygon points="${p}" fill="${fill}" stroke="${stroke}" stroke-width="${sw}" stroke-linejoin="round"/>`;
  const group=(x,y,k,s)=>`<g transform="translate(${x} ${y}) scale(${k})">${s}</g>`;
  const ellipse=(x,y,rx,ry,fill)=>`<ellipse cx="${x}" cy="${y}" rx="${rx}" ry="${ry}" fill="${fill}"/>`;
  function pine(x,y,scale) {
    return group(x,y,scale,ellipse(3,1,9,2,'#687b58')+line('M0 0v-13','#493f33',3)+
      poly('-9,-6 0,-28 9,-6 1,-3','#345948')+poly('0,-28 1,-3 9,-6','#254d40')+
      poly('-7,-13 0,-31 7,-13 0,-11','#477359')+poly('-4,-20 0,-33 4,-20','#749071'));
  }
  const boulder=(x,y,k)=>group(x,y,k,poly('-9,0 -6,-7 0,-10 8,-5 10,0 2,4','#818776','#596b5b',1)+poly('-6,-7 0,-10 8,-5 1,-4','#c7c6a1')+poly('1,-4 8,-5 10,0 2,4','#697c6c'));
  const crystal=(x,y,k,lit)=>group(x,y,k,poly('-6,-7 -1,-24 5,-18 7,-6 1,0',lit?'#e9c4fa':'#b58ecb','#514260',1.2)+poly('-1,-24 1,0 7,-6 5,-18',lit?'#bc83d6':'#8d6da7')+line('M-1 -22 1 -3',lit?'#fff5fa':'#dcc8e8',1.3));
  function symbol(kind,{open=false,lit=false,dir=0,selected=false}={}) {
    switch (kind) {
      case 'bud': return ellipse(0,2,15,4,'#7e8269')+crystal(-6,0,.75,lit)+crystal(7,1,.72,lit)+crystal(0,2,1.15,lit)+(lit?line('M-16 -20h5m-2.5 -2.5v5M11 -24h5m-2.5 -2.5v5','#fff1c1',1.8):'');
      case 'reserve':return pine(-8,-2,.64)+pine(8,-4,.74)+pine(0,5,1.04);
      case 'rock':return boulder(-7,-1,1.08)+boulder(5,1,1.2)+boulder(13,4,.42);
      case 'fork':return poly('-19,0 -6,-12 10,-13 22,-2 9,9 -6,11','#b48f68','#8c7558')+line('M-14 0h12l9 -7M-2 0l10 6','#483d32',4)+line('M-15 -1h12l10 -7M-3 -1l10 6','#ece0ad',1.3);
      case 'turn':{const a=Math.atan2([0,.63,.63,0,-.63,-.63][dir],[1,.5,-.5,-1,-.5,.5][dir])*180/Math.PI;return poly('-19,0 -6,-12 10,-13 21,-2 9,9 -6,11','#aaad84','#647d64')+`<g transform="rotate(${a})">${line('M-12 0h23m-6 -5 6 5 -6 5','#3c5647',3)}</g>`;}
      case 'gate':return poly('-19,0 -12,-11 3,-16 17,-7 20,3 6,10 -9,8',open?'#aaa485':'#59695e','#4e5a4d')+line(open?'M-12 1l9 -4 4 5 11 -5':'M-13 -5l10 -5 13 2m-22 10 11 -5 14 1','#ddd4a7',2);
      case 'well':return ellipse(0,5,20,6,'#6d7055')+poly('-18,-4 0,-13 18,-4 18,3 0,12 -18,3','#965534','#5e4835')+poly('-18,-4 0,-13 18,-4 0,5','#d98051','#8f5337')+poly('-10,-4 0,-8 10,-4 0,1','#483f30')+line('M0 -5v-18','#4e4b3b',2)+poly('1,-24 15,-21 1,-16','#be593b')+(selected?line('M-23 3l-5 -3 7 -4m44 7 5 -3 -7 -4','#813a23',2.5):'');
      default:return '';
    }
  }
  const descriptions={well:'震井',bud:'晶芽',reserve:'保护林',fork:'分流石',turn:'箭纹石',gate:'页岩',rock:'岩障'};
  function icon(kind) {return `<svg aria-hidden="true" viewBox="-27 -32 54 49">${symbol(kind)}</svg>`;}
  function noise(a,b,c=0) {const n=Math.sin(a*82.39+b*45.67+c*38.17+3.7)*6543.2;return n-Math.floor(n);}
  function contours() {
    let out='';
    for(const [x,y,k] of [[-35,88,1.7],[718,328,1.6],[80,485,.75]]) {
      for(let i=1;i<15;i++) {
        const points=[];
        for(let j=0;j<=96;j++){
          const a=Math.PI*2*j/96;
          const r=(12+i*9)*(1+.1*Math.sin(3*a+.7)+.13*Math.cos(4*a)+.07*Math.sin(6*a+i*.07));
          points.push((x+Math.cos(a)*r*k).toFixed(1)+','+(y+Math.sin(a)*r*k*.7).toFixed(1));
        }
        out+=line('M'+points.join(' L')+' Z','#72907a',i%4===0?.9:.55,'opacity=".34"');
      }
    }
    return out;
  }
  const backdrop=contours();
  function base(cell,step,i,selected) {
    const {q,r,kind}=cell,n=noise(q,r,i),k=step/76;
    const top=['#baaf86','#c4bb92','#b5b68c','#a7ae83','#cfc399','#c3bd97','#adb287'][Math.floor(n*7)];
    const shade=['#70816c','#697d65','#778870','#819175'][Math.floor(noise(r,q,5)*4)];
    const light=['#969d76','#a2a37c','#939878'][Math.floor(noise(q,r,2)*3)];
    const north= -31,upper=-15.5,lower=15.5,south=31,deep=20+n*11;
    let art=poly(`-38,${upper} 0,${north} 38,${upper} 38,${lower} 0,${south} -38,${lower}`,kind==='reserve'?'#87a481':top,'#687963',.9);
    art+=poly(`-38,${lower} 0,${south} 0,${south+deep} -38,${lower+deep}`,light,'#66765e',.8)+poly(`0,${south} 38,${lower} 38,${lower+deep} 0,${south+deep}`,shade,'#586e59',.8);
    for(const f of [.27,.53,.8]){
      const z=deep*f;
      art+=line(`M-37 ${lower+z}l12 5 8 2 16 8 10 -3 14 -7 14 -5`,'#536951',.85,'opacity=".68"');
    }
    for(let j=0;j<14;j++) {
      const x=(noise(q,r,j+20)-.5)*62, y=(noise(r,q,j+49)-.5)*(40-Math.abs(x)*.52);
      art+=line(`M${x} ${y}l${j%3+1.2} ${j%2?-.7:.5}`,'#69765a',.9,'opacity=".54"');
    }
    if(kind==='plain' && n>.65)art+=boulder(-10+n*12,0,n*.45)+line('M7 3l-2 -5m2 5 2 -6m-2 6 4 -3','#6b805c',1);
    if(kind==='well' && selected) art+=line('M-34 -13.2 0 -27.1 34 -13.2v26.4L0 27.1 -34 13.2z','#975333',2.4);
    return `<g transform="scale(${k})">${art}</g>`;
  }
  function draw(level,index,state,well,trace,endpoints,preview,animate) {
    const step = level.radius===2?94:68, dy=step*46.5/76, k=step/76;
    const pos=cell=>[(cell.q+cell.r*.5)*step+350,cell.r*dy+229-(noise(cell.q,cell.r,index)*4)];
    const cells=[...level.map.values()].sort((a,b)=>a.r-b.r || a.q-b.q);
    const layer=(cell,content)=>{const [x,y]=pos(cell);return `<g transform="translate(${x} ${y})">${content}</g>`;};
    const terrain=cells.map(c=>layer(c,base(c,step,index,c.i===well))).join('');
    const paths=trace.map(e=>{
      const [x,y]=pos(level.map.get(e.from)),[u,v]=pos(level.map.get(e.to));
      const midX=x+(u-x)*.47,midY=y+(v-y)*.47, wiggle=5*k;
      const d=`M${x} ${y}L${midX-wiggle} ${midY+wiggle}l${wiggle*2.1} ${-wiggle*1.4}L${u} ${v}`;
      return line(d,preview?'#724b31':'#6e432c',preview?2.8:5.5,preview?'stroke-dasharray="4 5"': '')+(preview?'':line(d,'#fdc478',2.6,animate?`class="fresh-line" pathLength="100" style="--delay:${e.depth*95}ms"`:''));
    }).join('');
    const stops=endpoints.map(key=>{
      const cell=level.map.get(key), [x,y]=pos(cell);
      const tone=cell.kind==='reserve'?'#b33425':'#644b32';
      return `<g class="end-mark" data-end="${key}" transform="translate(${x} ${y+2*k})"><ellipse rx="${18*k}" ry="${13*k}" fill="none" stroke="#fff1bb" stroke-width="5"/><ellipse rx="${18*k}" ry="${13*k}" fill="none" stroke="${tone}" stroke-width="2.3"/></g>`;
    }).join('');
    const glyphs=cells.map(c=>{
      const active=c.kind==='well'&&c.i===well;
      const art=symbol(c.kind,{open:!!(state.open&(1<<c.i)),lit:!!(state.awake&(1<<c.i)),dir:c.dir,selected:active});
      if(!art)return '';
      const isDetail=c.kind==='gate'||c.kind==='bud';
      const g=group(0,0,k,isDetail?`<g class="terrain-detail">${art}</g>`:art);
      if(c.kind!=='well')return layer(c,g);
      const name=String.fromCharCode(65+c.i);
      const tag=`<g transform="translate(${-18*k},${-19*k})"><g class="well-tag"><rect x="-8.5" y="-8.5" rx="3" width="17" height="17" fill="${active?'#9e4027':'#28463b'}" stroke="#f9ecc9" stroke-width="1.4"/><text text-anchor="middle" dominant-baseline="central" font-family="Arial,sans-serif" font-weight="bold" font-size="13" fill="#fff8de">${name}</text></g></g>`;
      return layer(c,`<g role="button" tabindex="0" data-mapwell="${c.i}" aria-pressed="${active}" aria-label="选择震井 ${name}"><ellipse rx="${34*k}" ry="${24*k}" fill="transparent"/>${g}${tag}</g>`);
    }).join('');
    let ticks='';
    for(let i=0;i<40;i++)ticks+=line(`M${i*18} 448v${i%5===0?5:2}`,'#738d79',.8);
    return `<svg viewBox="0 0 700 460" xmlns="http://www.w3.org/2000/svg" aria-label="地块俯视图，实线表示释放轨迹，虚线表示预判"><defs><pattern id="marks" width="26" height="26" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r=".8" fill="#adbc9c" opacity=".29"/></pattern><radialGradient id="sea"><stop stop-color="#3a5846"/><stop offset="1" stop-color="#213d35"/></radialGradient></defs><rect width="700" height="460" fill="url(#sea)"/><rect width="700" height="460" fill="url(#marks)"/>${backdrop}${ticks}<g transform="translate(644 57)" fill="#dfddbd" text-anchor="middle" font-size="10" font-family="Georgia"><text y="-18">N</text>${poly('0,-13 -5,6 0,2','#e4dec0')}${poly('0,-13 5,6 0,2','#869b83')}${line('M-8 10h16','#acb69b',.8)}</g><g class="specimen">${terrain}${paths}${stops}${glyphs}</g></svg>`;
  }
  return {draw,icon,descriptions};
})();
