"use strict";
const esc = s=>String(s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const Artwork=(()=>{
  const tree=(x,y,h)=>`<path fill="#364e47" d="M ${x} ${y-h} q -3 ${h*.48} -.8 ${h*.76} l .4 ${h*.24} h .8 l .4 -${h*.24} Q ${x+2.7} ${y-h*.5} ${x} ${y-h}Z"/>`;
  const drawings=[
    '<path fill="#eee3c5" stroke="#3b534e" stroke-width=".4" d="M-2 0l.85-12h2.3L2 0z"/><path fill="#a55943" d="M-1.65-5h3.3l-.25-2.5h-2.8zM-2-12h4l-.4-.65H-1.6zM-1.7-15l1.7-1.8 1.7 1.8z"/><path fill="#374c45" d="M-1.3-15h2.6v2.4h-2.6zM-.5-2h1v2h-1z"/><path fill="#e9d78d" d="M-.65-14.7H.65v1.7H-.65z"/>',
    [[-6,0,11],[-3,-.2,15],[0,0,17],[3,-.25,13],[6,0,8]].map(a=>tree(...a)).join(""),
    '<path fill="#384f49" d="M-7-1l2 2h9l3-2zM-.2-13h.45v12h-.45z"/><path fill="#f0e5cc" stroke="#9c886d" stroke-width=".28" d="M-.7-12v10h-5.8zM.8-10l4.5 8H.8z"/>',
    '<path fill="#f7e9cc" stroke="#51645a" stroke-width=".4" d="M-6-6h12v6H-6z"/><path fill="#a3664f" d="M-7-6l3-4.6h7.8L7-6z"/><path fill="#495951" d="M-4-4h1.3v1.6H-4zM0-4h1.5v4H0zM3-4h1.3v1.6H3z"/>'+tree(8,0,9),
    '<path fill="#d5c9a8" stroke="#546054" stroke-width=".4" d="M-2.8 0l1.3-10h3L3 0z"/><path fill="#995e49" d="M-2.1-10l2.2-2.8 2.4 2.8z"/><g stroke="#5b594c" stroke-width=".45" fill="#c9bc92" transform="translate(0 -9) rotate(24)">'+[0,90,180,270].map(r=>`<path transform="rotate(${r})" d="M0 0v-8h1.4v5H0"/>`).join("")+'</g>',
    Array.from({length:15},(_,i)=>{const x=(i-7)*.7,y=-3-(i*13%8);return `<path d="M${x} 0q-1 -3 ${x*.3} ${y}" fill="none" stroke="#475a43" stroke-width=".35"/><path d="M${x*1.3} ${y}l-.4-1.8" stroke="#76553e" stroke-width=".65"/>`}).join(""),""
  ];
  function graphic(d,c,guides=false){
    const w=d.width,h=d.height, idx=c.motif;
    if(c.scan) return `<image href="${c.scan}" x="-3" y="-3" width="${w+6}" height="${h+6}" preserveAspectRatio="none"/>`+(guides? guide(d,c):"");
    let art=`<rect x="-3" y="-3" width="${w+6}" height="${h+6}" fill="#e5d9b8"/>`;
    if(idx===0||idx===4) art+=`<circle cx="${w*.72}" cy="${h*.19}" r="${h*.052}" fill="#c78b67"/>`;
    for(let k=0;k<4;k++){
      const x=w*(.18+((idx*7+k*19)%63)/100),y=h*(.12+((idx*3+k*5)%15)/100);
      art+=`<path d="M${x} ${y}q1.1-.55 2 .7q.7-1 1.55-.8" stroke="#69766b" stroke-width=".28" fill="none"/>`;
    }
    for(const [j,l] of d.layers.entries()){
      const v=c.lines[l.key]; if(!v)continue;
      art+=`<path d="${Proof.path(v,w)} L ${w+3} ${h+3} H -3Z" fill="${l.color}"/>`;
      if(j===0 && idx!==2 && idx!==5)art+=`<g transform="translate(${w/2} ${v.mid}) scale(${Math.min(w/50,h/72)})">${drawings[idx]}</g>`;
      if(j===1){
        for(let k=0;k<12;k++){
          const x=w*(.07+((k*17+idx*11)%79)/100),y=v.mid+1.3+(k%5)*1.05;
          art+=`<path d="M${x} ${y}h${1.3+(k%3)*.9}" stroke="#768d80" stroke-width=".22"/>`;
        }
        if(idx===2)art+=`<g transform="translate(${w/2} ${v.mid+5})">${drawings[idx]}</g>`;
      }
      if(j===d.layers.length-1){
        if(idx===5)art+=`<g transform="translate(${w*.5} ${v.mid+.5})">${drawings[idx]}</g>`;
        for(let k=0;k<18;k++){
          const x=w*(.07+((k*11+idx*11)%82)/100),y=h-(1+(k*7%9))/80*h;
          art+=`<path d="M${x-.5} ${y-.45}l.6 .65 .15-1" fill="none" stroke="#a5b293" stroke-width=".22"/>`;
        }
      }
    }
    return art+(guides?guide(d,c):"");
  }
  function guide(d,c){
    return d.layers.filter(l=>c.lines[l.key]).map(l=>`<path d="${Proof.path(c.lines[l.key],d.width)}" stroke="#963a24" stroke-width=".3" stroke-dasharray="1 .6" fill="none"/>`).join("");
  }
  function svg(d,c,guides=false){return `<svg aria-label="${esc(c.name)}" viewBox="0 0 ${d.width} ${d.height}" xmlns="http://www.w3.org/2000/svg">${graphic(d,c,guides)}</svg>`;}
  return {graphic,svg};
})();
