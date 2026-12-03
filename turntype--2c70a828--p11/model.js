'use strict';
const TurnModel = (() => {
  const g = typeof module === 'undefined' ? TurnGeometry : require('./geometry.js');
  // Seven five-bit rows. The compact capitals are guides for hand carving.
  const alphabet = {
    A:'0e11111f111111',B:'1e11111e11111e',C:'0f10101010100f',D:'1e11111111111e',
    E:'1f10101e10101f',F:'1f10101e101010',G:'0f10101711110f',H:'1111111f111111',
    I:'1f04040404041f',J:'0702020212120c',K:'11121418141211',L:'1010101010101f',
    M:'111b1515111111',N:'11191915131311',O:'0e11111111110e',P:'1e11111e101010',
    Q:'0e11111115120d',R:'1e11111e141211',S:'0f10100e01011e',T:'1f040404040404',
    U:'1111111111110e',V:'11111111110a04',W:'1111111515150a',X:'11110a040a1111',
    Y:'11110a04040404',Z:'1f01020408101f'
  };
  function guide(letter) {
    const middle = alphabet[letter].match(/../g).map(h=>'0'+parseInt(h,16).toString(2).padStart(5,'0')+'0');
    return ['0000000',...middle,'0000000'];
  }
  const M=['1100011','1110111','1111111','1101011','1100011','1100011','1100011','1100011','1100011'];
  const O=['0111110','1111111','1100011','1100011','1100011','1100011','1100011','1111111','0111110'];
  const N=['1100011','1110011','1110011','1111011','1101011','1101111','1100111','1100111','1100011'];
  function project(front,back,grids) {
    front = front.trim(); back = back.trim();
    if (!/^[A-Za-z]{1,12}$/.test(front) || !/^[A-Za-z]{1,12}$/.test(back)) throw Error('请输入 1 至 12 个 A–Z 字母。');
    front=front.toUpperCase(); back=back.toUpperCase();
    if (front.length !== back.length) throw Error('两行字数需相同，才能逐格配对。');
    return {format:'turntype',version:1,front,back,grids:grids ? grids.map(rows=>rows.slice()) : [...front].map(guide)};
  }
  function sample(id) {
    if (id === 'no') return project('NO','ON',[N,O]);
    return project('MOM','WOW',[M,O,M]);
  }
  function read(raw) {
    if (!raw || raw.format!=='turntype' || raw.version!==1 || typeof raw.front!=='string' || typeof raw.back!=='string') throw Error('请选择有效的 Turntype v1 工程。');
    if (!/^[A-Z]{1,12}$/.test(raw.front) || !/^[A-Z]{1,12}$/.test(raw.back) || raw.front.length!==raw.back.length ||
      !Array.isArray(raw.grids) || raw.grids.length!==raw.front.length ||
      !raw.grids.every(glyph=>Array.isArray(glyph) && glyph.length===g.rows && glyph.every(row=>typeof row==='string' && /^[01]{7}$/.test(row)))) throw Error('工程字词或像素数据损坏。');
    return project(raw.front,raw.back,raw.grids);
  }
  function turnGrid(rows) { return [...rows].reverse().map(row=>[...row].reverse().join('')); }
  function view(p,turned) { return turned ? [...p.grids].reverse().map(turnGrid) : p.grids; }
  function dot(p,turned,slot,x,y,ink) {
    const [j,u,v]=g.locate(p.front.length,turned,slot,x,y);
    const row=p.grids[j][v];
    const next=row.slice(0,u)+(ink?'1':'0')+row.slice(u+1);
    p.grids[j][v]=next;
    return next!==row;
  }
  function rects(grids,offsetX=0,offsetY=0) {
    const parts=[];
    grids.forEach((glyph,i)=>glyph.forEach((row,y)=>[...row].forEach((v,x)=>{
      if(v==='1') parts.push('<rect x="'+(offsetX+i*(g.cols+g.tracking)+x)+'" y="'+(offsetY+y)+'" width="1" height="1"/>');
    })));
    return parts.join('');
  }
  function exportSvg(p,turned=false) {
    const wordWidth=g.width(p.front.length), width=wordWidth+12, height=19;
    const title=turned?p.back+' / '+p.front:p.front+' / '+p.back;
    // Centered stock, corner marks and type share one rotational center.
    let marks='';
    for (const x of [2,width-2]) for (const y of [2,height-2])
      marks+='<circle cx="'+x+'" cy="'+y+'" r=".24"/>';
    return '<svg xmlns="http://www.w3.org/2000/svg" width="'+(width*3)+'mm" height="57mm" viewBox="0 0 '+width+' '+height+'"><title>'+title+'</title><rect width="'+width+'" height="'+height+'" fill="#fff0ca"/><rect x=".8" y=".8" width="'+(width-1.6)+'" height="'+(height-1.6)+'" rx=".25" fill="none" stroke="#782b45" stroke-width=".11"/><g fill="#782b45">'+marks+'</g><g id="ink" fill="#782b45" shape-rendering="crispEdges">'+rects(view(p,turned),6,5)+'</g></svg>';
  }
  return {guide,project,sample,read,turnGrid,view,dot,rects,exportSvg};
})();
if (typeof module!=='undefined') module.exports=TurnModel;
