/* Two registered views of one physical mark. The joins use stable IDs. */
(function(host){
  const P=host.Parade;
  function routes(key){
    const before=P.assemble(key,0),after=new Map(P.assemble(key,1).map(s=>[s.id,s]));
    return before.map(a=>({id:a.id,source:a.i,side:a.side,name:a.name,stops:[a,after.get(a.id)]}));
  }
  function subset(book,mode,value,phase){
    return book.filter(r=>mode==="source"?r.source===value:r.stops[phase].dest===value);
  }
  function outline(s){
    const pts=s.coords.map(p=>p.join(",")).join(" "), w=s.tag==="polyline"?s.width:0;
    const border=(color,width)=>'<'+s.tag+' points="'+pts+'" fill="none" stroke="'+color+'" stroke-width="'+width+'" stroke-linejoin="round" stroke-linecap="round"/>';
    return '<g data-pin="'+s.id+'" pointer-events="none">'+border("#fffbea",w+2.1)+border("#a32648",w+.65)+'</g>';
  }
  function windowSVG(book,pin,phase){
    const s=pin.stops[phase], marks=book.map(r=>r.stops[phase]).filter(m=>m.dest===s.dest);
    const ys=marks.flatMap(m=>m.coords.map(pt=>pt[1])),y=Math.min(...ys)-3,h=Math.max(...ys)-y+3,x=P.pitch*s.dest;
    return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="'+x+' '+y+' '+P.pitch+' '+h+'" role="img" aria-label="第'+(phase+1)+'站 '+P.labels[s.dest]+' 位的 '+s.id+'">'+marks.map(m=>P.mark(m)).join("")+'<path d="M'+x+' 0h'+P.pitch+'" fill="none" stroke="#827461" stroke-width=".5" stroke-dasharray="2 2"/>'+outline(s)+'</svg>';
  }
  host.Tracing={routes,subset,outline,windowSVG};
})(typeof module==="object" && module.exports?module.exports:globalThis);
