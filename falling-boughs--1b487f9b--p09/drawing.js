/* Original vector plate. The same shore and stable graph coordinates are used in every replay. */
const TideDrawing=(()=>{
  const palette={B:'#245b78',R:'#af503a'}, paper='#f2eddd';
  const pt=(data,i)=>{const [x,y]=data.nodes[i];return [+(291+(x-291)*1.12).toFixed(1),y];};
  const line=(d,attr)=>'<path d="'+d+'" '+attr+'/>';
  const rock='M40 315 Q76 309 98 308 L126 302 151 301 165 294 188 295 211 285 237 287 250 280 269 281 282 276 304 279 317 276 338 281 355 279 374 286 399 285 417 296 444 301 459 301 482 310 Q513 310 548 316 C492 322 448 321 408 325 Q306 339 204 326 Q131 325 40 315Z';
  const stratum=[
    'M64 314 Q118 311 141 307 L168 303 190 304 214 294 238 295 265 287 283 287 309 283 332 288 352 286 378 293 399 294 422 302 449 307 483 315',
    'M82 316 Q128 313 155 310 L175 307 194 308 219 299 243 299 265 292 284 294 312 288 342 294 362 292 391 300 411 301 437 308 472 316',
    'M110 317 Q152 314 168 312 L194 312 221 304 247 304 268 298 286 299 312 294 342 299 364 298 391 306 416 306 445 314',
    'M132 318 L169 315 194 316 225 309 250 309 273 304 289 304 315 299 343 304 368 304 399 310 422 312 446 318',
    'M163 319 L198 319 229 314 253 314 275 310 291 309 318 305 345 309 371 309 401 315 425 317',
    'M193 322 L231 319 255 318 278 315 293 314 320 310 347 315 374 314 402 320',
    'M228 322 L260 322 281 319 296 319 323 316 352 320 375 319',
    'M259 325 L280 323 305 323 325 321 354 324'];
  function shore(){
    let out='<defs><pattern id="dot" width="12" height="12" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r=".65" fill="#788774" opacity=".29"/></pattern><pattern id="sun" width="4" height="4" patternUnits="userSpaceOnUse" patternTransform="rotate(26)"><path d="M0 0V4" stroke="#b86140" stroke-width="1.1"/></pattern><clipPath id="cliff"><path d="'+rock+'"/></clipPath></defs><rect width="580" height="349" fill="'+paper+'"/><rect x="15" y="6" width="550" height="319" fill="url(#dot)" opacity=".55"/>';
    out+='<g stroke="#adb3a2" fill="none" stroke-width=".65">';
    for(let j=0;j<12;j++){
      const y=273+j*6.7;
      out+=line('M-8 '+y+' C52 '+(y-6)+' 62 '+(y+2)+' 102 '+(y-3)+' S166 '+(y-9)+' 204 '+(y-4)+' S276 '+(y+4)+' 337 '+(y-1)+' S390 '+(y-10)+' 438 '+(y-3)+' S512 '+(y+6)+' 589 '+(y-1),'opacity="'+(j<3?.42:.82)+'"');
    }
    out+='</g><g transform="translate(77 68)"><circle r="20" fill="#e9d6b4"/><circle r="20" fill="url(#sun)" stroke="#b8794e" stroke-width=".65"/><path d="M-30 9h23m6 0h24m-40 5h17m5 0h26" stroke="'+paper+'" stroke-width="2"/></g>';
    out+='<g stroke="#626f60" fill="none" stroke-linecap="round" stroke-width="1.1"><path d="M114 82q4-2 8 2q2-5 7-4M132 67q3-1 6 2q1-4 5-4M105 94q3-1 5 1q1-3 4-3"/></g>';
    out+='<g transform="translate(524 48)" stroke="#707b68" fill="none" stroke-width=".75"><circle r="14"/><path d="M0-20v40m-20-20h40M-9-9l18 18m-18 0L9-9"/><path d="m0-17 4 17-4-2-4 2z" fill="#586d60"/><text y="-24" text-anchor="middle" fill="#536556" stroke="none" font-size="8" font-family="monospace">N</text></g>';
    out+=line(rock,'fill="#d7d4b9" stroke="#71816e" stroke-width="1.45"');out+='<g clip-path="url(#cliff)" fill="none" stroke="#859079" stroke-width=".85">'+stratum.map(d=>line(d,'')).join('')+'</g>';
    out+='<g stroke="#75836f" fill="none" stroke-width=".8" opacity=".8">';
    for(let j=0;j<27;j++){
      const x=156+((j*71)%285),y=301+((j*11)%15);
      out+=line('M'+x+' '+y+'q3-1 6 0','');
    }
    out+='</g><g font-family="monospace" font-size="7" letter-spacing="1.2" fill="#728171"><text x="18" y="336">L.W.M.</text><text x="561" y="336" text-anchor="end">TIDAL SECTION</text></g>';
    return out;
  }
  const backdrop=shore();
  function path(data,e){
    const [ax,ay]=pt(data,e.a),[bx,by]=pt(data,e.b);
    const dx=bx-ax,dy=by-ay,len=Math.hypot(dx,dy),bend=(e.i%2===0?1:-1)*Math.min(7,len*.08);
    const cx=(ax+bx)/2-dy/len*bend,cy=(ay+by)/2+dx/len*bend;
    return {d:'M'+ax+' '+ay+'Q'+cx+' '+cy+' '+bx+' '+by,x:.25*ax+.5*cx+.25*bx,y:.25*ay+.5*cy+.25*by};
  }
  function graph(b,mask,side,selected,fallen,interactive){
    const data=b.data; let g='', badges='',joints='';
    const points=new Set();
    for(const e of b.edges){
      if(!b.alive(mask,e.i))continue;
      points.add(e.a);points.add(e.b);
      const {d,x,y}=path(data,e), active=selected===e.i,falls=fallen.includes(e.i),color=palette[e.side];
      g+='<g opacity="'+(falls?.28:1)+'">'+(active?line(d,'fill="none" stroke="#d39a42" stroke-width="15" stroke-linecap="round"'):'')+line(d,'class="edge-main" fill="none" stroke="'+color+'" stroke-width="8" stroke-linecap="round"');
      if(e.side==='R')g+=line(d,'fill="none" stroke="#f0c7a6" stroke-width="2.4" stroke-dasharray="4 7" stroke-linecap="round"');
      g+='</g>';
      const can=interactive&&side===e.side,at='translate('+x+' '+y+')';
      badges+='<g '+(can?'class="edge-hit" data-edge="'+e.i+'" tabindex="0" role="button" aria-label="预览 '+e.key+'" aria-pressed="'+active+'"':'')+'>'+ (can?line(d,'fill="none" stroke="transparent" stroke-width="25"'):'')+'<g transform="'+at+'" opacity="'+(falls?.5:1)+'"><rect x="-13" y="-8" width="26" height="16" rx="3" fill="'+(active?'#e6bd6a':paper)+'" stroke="'+color+'" stroke-width="1.1"/><text y="3.3" text-anchor="middle" font-weight="700" font-size="10.4" font-family="monospace" fill="'+color+'">'+e.key+'</text></g></g>';
    }
    for(const i of points){const [x,y]=pt(data,i); if(!data.roots.includes(i))joints+='<circle cx="'+x+'" cy="'+y+'" r="3.3" fill="'+paper+'" stroke="#485a4e" stroke-width="1.7"/>';}
    for(const i of data.roots){const [x,y]=pt(data,i);joints+='<g transform="translate('+x+' '+y+')"><path d="M-9 2l6-7h6l6 7z" fill="#344f46"/><path d="M-11 4h22m-18 3h14" stroke="#344f46" stroke-width="1.5"/></g>';}
    return g+joints+badges;
  }
  function plate(b,mask,side,selected,fallen,interactive){
    return '<svg viewBox="0 10 580 336" xmlns="http://www.w3.org/2000/svg" aria-label="'+b.data.name+'棋盘">'+backdrop+graph(b,mask,side,selected,fallen,interactive)+'</svg>';
  }
  function miniature(b){
    const paths=b.edges.map(e=>line(path(b.data,e).d,'fill="none" stroke="'+palette[e.side]+'" stroke-width="13" stroke-linecap="round"')).join('');
    return '<svg viewBox="65 54 446 270" aria-hidden="true">'+paths+'<path d="M65 296q80-12 151-7t125-2 170 7" fill="none" stroke="#7c8876" stroke-width="7"/></svg>';
  }
  return {plate,miniature};
})();
