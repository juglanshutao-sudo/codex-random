/* Original ink illustration and the live vector sorting floor. */
const DeskArt = (() => {
  const pad = n => String(n).padStart(2,'0');
  const ink = '#214d46';
  function stamp(i){
    const waves=Array.from({length:7},(_,y)=>`<path d="M12 ${76+y*2.3} q16 -4 32 -1t35 0t37 -2t35 1"/>`).join('');
    const hatch=Array.from({length:11},(_,i)=>`<path d="M${44+i*3} 74l8 -7"/>`).join('');
    const scene=[
      `<circle cx="119" cy="39" r="11" fill="#e6deae"/><path d="M12 73l26-3 25-10 20 8 17 2 44-1v9H12z" fill="${ink}"/><path d="M49 65l4-29h12l4 30z" fill="#efebcc" stroke="${ink}" stroke-width="1.5"/><path d="M52 36v-8h14v8zm-2-8 9-7 9 7z" fill="${ink}"/><path d="M50 55l16-5-1-6-14 5zm7-19h2v-6h-2zm3 25h4v5h-4z" fill="${ink}"/><path d="M74 42q10 0 15 6 5-10 18-9-13 3-17 13-6-6-16-10zM21 46q8-1 12 3 3-5 9-5l-9 8z" fill="${ink}"/>`,
      `<circle cx="115" cy="37" r="11" fill="#e6deae"/><path d="M12 74l30-24 12 7 25-21 30 27 16-9 21 15v10H12z" fill="${ink}"/><path d="M60 59l19-19 14 12-10-5-7 9-2-7z" fill="#e8e3bc"/><g stroke="${ink}" stroke-width="2"><path d="M44 57l3-32m-9 11h18m-16-5h14m-8 7 7 19"/></g>`,
      `<path d="M107 25a15 15 0 1 0 17 18 15 15 0 0 1-17-18z" fill="#eee6b3"/><path d="M12 73l19-8h22V52h8v-7h8v7h6v14h6V44h9v-9l4-6 3 6v8h7v23h14v-7h10v9h16v9H12z" fill="${ink}"/><path d="M30 36h6m-3-3v6m102 9h6m-3-3v6m-60-18h4m-2-2v4" stroke="${ink}"/>`][i];
    const cuts=[];
    for(let x=2;x<160;x+=9) cuts.push(`<circle cx="${x}" cy="1" r="2.7"/><circle cx="${x}" cy="110" r="2.7"/>`);
    for(let y=4;y<111;y+=9) cuts.push(`<circle cx="1" cy="${y}" r="2.7"/><circle cx="159" cy="${y}" r="2.7"/>`);
    return `<svg viewBox="0 0 275 139"><defs><mask id="perf"><rect width="160" height="111" fill="white"/><g fill="black">${cuts.join('')}</g></mask></defs><g transform="translate(20 17) rotate(-7 80 55)"><g mask="url(#perf)"><rect width="160" height="111" fill="#bdd4b4"/><rect x="8" y="8" width="144" height="95" fill="none" stroke="${ink}"/><rect x="11" y="11" width="138" height="89" fill="none" stroke="${ink}" stroke-width=".6"/>${scene}<g stroke="${ink}" stroke-width=".7" fill="none">${waves}${hatch}</g><text x="17" y="22" fill="${ink}" font-family="monospace" font-weight="bold" font-size="8">POSTERN POST</text><text x="143" y="23" text-anchor="end" fill="${ink}" font-family="Georgia" font-size="12">0${i+1}</text><text x="80" y="98" text-anchor="middle" fill="${ink}" font-family="Georgia" font-weight="bold" font-size="9.5" letter-spacing="1">${Postern.routes[i].name.toUpperCase()}</text></g></g><g opacity=".72" stroke="#59554a" fill="none" transform="rotate(9 184 69)"><circle cx="186" cy="69" r="30"/><circle cx="186" cy="69" r="25" stroke-width=".7"/><path d="M159 63h53m-54 12h53"/> ${[0,1,2,3].map(k=>`<path d="M211 ${52+k*8}q14-5 26 0t32 0"/>`).join('')}<g stroke="none" fill="#59554a" text-anchor="middle" font-family="monospace"><text x="186" y="58" font-size="7">TRANSIT</text><text x="186" y="72" font-size="9">RT · 0${i+1}</text><text x="186" y="84" font-size="6">POSTERN</text></g></g></svg>`;
  }
  const env=(side,size)=>`<g transform="scale(${size})" stroke-linejoin="round"><rect x="-16" y="-11" width="32" height="22" rx="1.6" fill="${side==='P'?'#ef8b64':'#c2dbdc'}" stroke="#0f2d2a" stroke-width="2"/><path d="M-15-9 0 2 15-9m-30 18 9-7m21 7-9-7" fill="none" stroke="${ink}" stroke-width="1.4"/>${side==='R'?'<path d="M7 -8h5v4H7z" fill="#427170"/>':'<circle cy="2" r="2.1" fill="#a0442c"/>'}</g>`;
  function floor(route,s,action,animate,forecast=false){
    const narrow=window.matchMedia('(max-width:600px)').matches, W=narrow?390:740, H=narrow?235:248;
    const left=narrow?24:35, dx=(W-2*left)/6, X=c=>left+dx*(c+1), Y=r=>52+r*(narrow?69:73), font=narrow?10:11;
    const labels=['A','B','C'], next=s.tick+1, pending=next<=route.pulses;
    const bits=[`<defs><pattern id="grain" width="8" height="8" patternUnits="userSpaceOnUse"><circle cx="2" cy="2" r=".58" fill="#b5cbbc" opacity=".17"/></pattern></defs><rect width="${W}" height="${H}" fill="url(#grain)"/>`];
    const label=(x,y,txt,color='#c2d1be',size=font)=>`<text x="${x}" y="${y}" text-anchor="middle" font-size="${size}" fill="${color}" font-family="monospace">${txt}</text>`;
    const relayX=X(2);bits.push(`<rect x="${relayX-dx*.29}" y="30" width="${dx*.58}" height="${Y(2)-8}" rx="6" fill="#59725c" fill-opacity=".32" stroke="#b9ac75" stroke-dasharray="4 4"/>`);
    for(let x=0;x<5;x++){bits.push(label(X(x),18,x===2?'RELAY':pad(x+1),x===2?'#e7cc91':'#b7c7b8'));if(x!==2)bits.push(`<path d="M${X(x)} 31V${Y(2)+26}" stroke="#648477" stroke-dasharray="2 9" opacity=".45"/>`);}
    for(let r=0;r<3;r++){
      const y=Y(r);bits.push(`<path d="M${left} ${y} H${W-left}" stroke="#738c7c" stroke-width="1.6"/>`);
      for(let c=0;c<5;c++){const x=X(c); bits.push(`<circle cx="${x}" cy="${y}" r="${c===2?13:6}" fill="${c===2?'#334e42':'#284d47'}" stroke="${c===2?'#d8c590':'#aec1ab'}" stroke-width="1.6"/>`);if(c===2)bits.push(label(x,y+5,action.gate===0?'→':action.gate<0?'↗':'↘','#f1d695',17));}
      for(const side of [-1,5]){bits.push(`<rect x="${X(side)-14}" y="${y-15}" width="28" height="30" rx="3" fill="#234941" stroke="#9aad98"/>`);bits.push(label(X(side),y+5,labels[r],'#eee7cd',16));}
    }
    if(pending&&action.lane!==-1&&s.used<route.stock)bits.push(`<g transform="translate(${X(-1)+9} ${Y(action.lane)-13}) rotate(-8)">${env('P',.78)}</g>`);
    if(pending&&route.incoming[next]!==undefined)bits.push(`<g transform="translate(${X(5)-9} ${Y(route.incoming[next])-13}) rotate(8)">${env('R',.78)}</g>`);
    if(forecast&&pending){
      const future=Postern.advance(route,s,action);
      for(const {from,to} of future.motions){bits.push(`<path d="M${X(from.x)} ${Y(from.y)} L${X(to.x)} ${Y(to.y)}" stroke="${from.side==='P'?'#ffb18a':'#d2e8e9'}" stroke-width="3" opacity=".7" stroke-dasharray="3 5"/><circle cx="${X(to.x)}" cy="${Y(to.y)}" r="13" stroke="#e5e6c9" fill="none" stroke-dasharray="3 3"/>`);}
    }
    for(const p of s.pieces){const f=s.motions.find(m=>m.to.id===p.id)?.from||p;bits.push(`<g transform="translate(${X(p.x)} ${Y(p.y)})"><g class="${animate?'motion':''}" style="--dx:${X(f.x)-X(p.x)}px;--dy:${Y(f.y)-Y(p.y)}px">${env(p.side,narrow?.87:1.12)}</g></g>`);}
    if(animate)for(const event of s.events.filter(e=>e.kind==='edge'||e.kind==='cell')){
      for(const id of event.ids){const {from}=s.motions.find(m=>m.from.id===id);
        bits.push(`<g transform="translate(${X(event.x)} ${Y(event.y)})"><g class="impact-motion" style="--dx:${X(from.x)-X(event.x)}px;--dy:${Y(from.y)-Y(event.y)}px">${env(from.side,narrow?.87:1.12)}</g></g>`);}
    }
    for(const e of s.events.filter(e=>e.kind==='cell'||e.kind==='edge'))bits.push(`<g transform="translate(${X(e.x)} ${Y(e.y)})" class="${animate?'impact-symbol':''}"><circle r="12" fill="#f1cb87" stroke="#23413b" stroke-width="2"/><path d="m-4-4 8 8m0-8-8 8" stroke="#293f35" stroke-width="2.5"/></g>`);
    bits.push(label(left+7,H-7,'OUT →','#f3ab86',font));bits.push(label(W-left-11,H-7,'← IN','#c9e0de',font));
    const desc=s.pieces.map(p=>`${p.side==='P'?'outbound':'return'} ${labels[p.y]}${p.x+1}`).join(', ')||'No letters on the floor';
    return `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Pulse ${s.tick}. ${desc}.">${bits.join('')}</svg>`;
  }
  return {stamp,floor};
})();
