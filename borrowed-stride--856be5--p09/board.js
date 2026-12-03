/* Every object is drawn in board coordinates. No external assets or fonts. */
const StreetBoard=(()=>{
  const ink="#304b41", colors=["#c64728","#315f94"], tints=["#fae1c6","#d4e2e4"];
  const at=p=>[87+(p%5)*76,65+Math.floor(p/5)*76];
  const xy=(p)=>at(p).join(" ");
  const middle=(x,y,body)=>'<g transform="translate('+x+' '+y+')">'+body+'</g>';
  function building(n){
    const tall=n%3===0?12:0;
    const shell='<path d="M-24 13l29 8 23-12-28-8z" fill="#66776a" opacity=".32"/>'+
      '<path d="M-22 -9l27 7 21-10v25L5 24l-27-7z" fill="#789080" stroke="'+ink+'" stroke-width="1.5"/>'+
      '<path d="M5 -2l21-10v25L5 24z" fill="#496b5a" stroke="'+ink+'"/>'+
      '<path d="M-25 -10L-3 -21l32 8L6 0z" fill="#c5c5a8" stroke="'+ink+'" stroke-width="2"/>'+
      '<path d="M-19 -10l17-8 23 6-16 8z" fill="#91aa91"/>'+
      '<path d="M-17 1l5 1v7l-5-1zm10 3l5 1v7l-5-1zm19 1l4-2v7l-4 2zm7-4l4-2v7l-4 2z" fill="#e6d7a2"/>';
    const top=n%3===0?'<path d="M-12 -14v-10l9-5 11 3v10l-9 5z" fill="#b7bda5" stroke="'+ink+'"/><path d="M-12 -24l11 3 9-5M-1 -21v9" fill="none" stroke="'+ink+'"/>':
      n%3===1?'<path d="M-20 -2l23 6-4 5-22-6z" fill="#e4b475" stroke="'+ink+'"/><path d="M-15 -1l-4 5m11-3l-4 5m11-3l-4 4" stroke="'+ink+'" stroke-width="2"/>':
      '<path d="M-12 -14l13-6 9 2-13 7zM-7 -11l13-6" fill="#e0ddc5" stroke="'+ink+'"/>';
    return '<g transform="translate(0 '+(tall?2:0)+')">'+shell+top+'</g>';
  }
  function pawn(side,small){
    return '<g transform="scale('+(small?.8:1)+')"><ellipse cx="1" cy="9" rx="19" ry="6" fill="#294437" opacity=".22"/>'+
      (side===0?'<circle cy="-1" r="17" fill="#82351f" stroke="#faf2d7" stroke-width="2"/><circle cy="-4" r="16" fill="'+colors[0]+'" stroke="#77361e" stroke-width="1.5"/><path d="M-8 1l8-13 8 13z" fill="#fff5d7"/>':
      '<rect x="-16" y="-18" width="32" height="33" rx="6" fill="#23466d" stroke="#faf2d7" stroke-width="2"/><rect x="-16" y="-21" width="32" height="31" rx="6" fill="'+colors[1]+'" stroke="#284c70" stroke-width="1.5"/><path d="M-8 -9h16L0 3z" fill="#fff5d7"/>')+'</g>';
  }
  function pathMark(r,side,borrow){
    if(!r)return "";
    const [x,y]=at(r.to);
    if(r.blocked){
      const [ox,oy]=r.obstacle, [sx,sy]=at(r.from),dx=(ox-r.from%5)*76,dy=(oy-Math.floor(r.from/5))*76;
      const length=Math.hypot(dx,dy)||1, ex=sx+dx/length*32,ey=sy+dy/length*32;
      return '<path d="M'+sx+' '+sy+'L'+ex+' '+ey+'" fill="none" stroke="'+colors[side]+'" stroke-width="4" stroke-dasharray="4 3"/>'+middle(ex,ey,'<circle r="10" fill="#fff4db" stroke="'+colors[side]+'" stroke-width="2"/><path d="M-4 -4l8 8m-8 0l8-8" stroke="'+colors[side]+'" stroke-width="2"/>');
    }
    const trail=r.path.map(xy).join(" L");
    return '<path d="M'+trail+'" fill="none" stroke="#f5efd7" stroke-width="9"/><path d="M'+trail+'" fill="none" stroke="'+colors[side]+'" stroke-width="4.5" '+(borrow?'stroke-dasharray="7 5"':'')+'/>'+
      middle(x,y,'<circle r="11" fill="'+tints[side]+'" stroke="'+colors[side]+'" stroke-width="2.5"/><circle r="3.5" fill="'+colors[side]+'"/>');
  }
  function render(m,s,rec,caption){
    let chunks=['<svg role="img" aria-label="'+caption+'" viewBox="0 0 482 442"><defs><pattern id="hatch" width="5" height="5" patternUnits="userSpaceOnUse" patternTransform="rotate(35)"><path d="M0 0v5" stroke="#718472" stroke-width="1" opacity=".3"/></pattern><pattern id="paper" width="8" height="8" patternUnits="userSpaceOnUse"><circle cx="2" cy="3" r=".6" fill="#87907b" opacity=".34"/></pattern></defs><rect width="482" height="442" rx="10" fill="#d6dbc5"/><rect x="6" y="6" width="470" height="430" rx="6" fill="none" stroke="#899981"/><rect x="48" y="26" width="382" height="382" rx="4" fill="#b4bba5" stroke="#576b58" stroke-width="2"/>'];
    for(let i=0;i<5;i++){
      chunks.push('<g fill="#445c4b" text-anchor="middle" font-family="monospace" font-weight="bold" font-size="11"><text x="'+(87+i*76)+'" y="20">'+"ABCDE"[i]+'</text><text x="32" y="'+(69+i*76)+'">'+(i+1)+'</text><text x="445" y="'+(69+i*76)+'">'+(i+1)+'</text></g>');
    }
    for(let p=0;p<25;p++){
      const [x,y]=at(p),goal=m.goals.indexOf(p),wall=m.walls.includes(p);
      let tile='<rect x="-34.5" y="-34.5" width="69" height="69" rx="3" fill="'+(wall?'#b0bda5':goal>=0?tints[goal]:(p%3?'#e7e6cc':'#dedfc4'))+'" stroke="#91a18c"/><rect x="-33" y="-33" width="66" height="66" fill="url(#'+(wall?'hatch':'paper')+')"/>';
      if(goal>=0)tile+='<path d="M-25 -20v-6h20m10 52h20v-6" fill="none" stroke="'+colors[goal]+'" stroke-width="2"/><path d="M-8 13v-28l19 5-19 7" fill="'+colors[goal]+'" stroke="'+colors[goal]+'" stroke-width="2"/>';
      else if(wall)tile+=building(p);
      else tile+='<path d="M-3 0h6m-3 -3v6" stroke="#99a890" stroke-width="1.2"/>';
      chunks.push(middle(x,y,tile));
    }
    // Crosswalks along the seams form street furniture outside playable squares.
    for(let i=0;i<4;i++)for(let j=0;j<5;j++){
      if((i+j)%3===0)chunks.push(middle(125+i*76,65+j*76,'<path d="M-3 -8h6m-6 4h6m-6 4h6m-6 4h6m-6 4h6" stroke="#f5f0db" stroke-width="2"/>'));
    }
    if(rec){chunks.push(pathMark(rec.own,rec.a,false),pathMark(rec.forced,1-rec.a,true));}
    s.pos.forEach((p,i)=>{let [x,y]=at(p);const shared=s.pos[1-i]===p;if(shared)x+=i?13:-13;chunks.push(middle(x,y,pawn(i,shared)));});
    chunks.push('<g fill="#506953" font-family="monospace" font-weight="bold" font-size="9" letter-spacing="1"><text x="49" y="425">'+m.en+' / 1:500</text><text x="431" y="425" text-anchor="end">N ↑</text></g></svg>');
    return chunks.join("");
  }
  return {render,colors};
})();
