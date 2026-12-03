/* Coordinates in millimetres. Phase zero points to twelve o'clock. */
(function (root) {
  const count = 72;
  const radii = [12, 20, 28, 36, 44, 52];
  const wrap = n => ((n % count) + count) % count;
  const editions = [
    { id: 'opening', name: '开', english: 'Aperture', no: '01',
      text: '六道墨弧从内圈的短音逐级张开。沿半径往外读，同一次停顿被慢慢推迟。',
      intervals: [[[3,6]],[[4,10]],[[5,14]],[[6,18]],[[7,22]],[[8,26]]] },
    { id: 'return', name: '回', english: 'Refrain', no: '02',
      text: '一声分作两声。六环的第一弧向右行，第二弧逐圈折返，最外环只留下窄窄一拍白。',
      intervals: [[[2,5],[29,32]],[[4,7],[27,30]],[[6,10],[25,29]],[[8,12],[23,27]],[[10,15],[21,26]],[[12,17],[18,23]]] },
    { id: 'offbeat', name: '错拍', english: 'Crossbeat', no: '03',
      text: '三次落墨，六个起点。长短弧轮流抢在相邻环之前，转过界线后一起沉入半圈长黑。',
      intervals: [[[1,4],[11,17],[26,28]],[[3,9],[14,16],[24,27]],[[5,7],[12,15],[28,34]],[[2,5],[16,22],[27,29]],[[4,10],[19,21],[29,32]],[[7,9],[15,18],[25,31]]] }
  ];
  function ink(edition, ring, materialCell) {
    const n = wrap(materialCell);
    return n >= 36 || edition.intervals[ring].some(([a,b]) => a <= n && n < b);
  }
  function sample(edition,ring,phase,direction) {
    return ink(edition, ring, -phase * direction);
  }
  function pulseRects(edition,ring,direction,height) {
    let shapes = '';
    let start = null;
    for (let cell = 0; cell <= count; cell++) {
      const black = cell < count && sample(edition,ring,cell,direction);
      if (black && start === null) start=cell;
      if (!black && start !== null) {
        shapes += '<rect x="'+start+'" width="'+(cell-start)+'" height="'+height+'"/>';
        start=null;
      }
    }
    return shapes;
  }
  function point(radius, angle) {
    const a = angle * Math.PI / 180;
    return [radius * Math.sin(a), -radius * Math.cos(a)].map(v => +v.toFixed(5));
  }
  function sector(inner, outer, start, end) {
    const startAngle = start * 5 - 2.5, endAngle = end * 5 - 2.5;
    const big = end - start > 36 ? 1 : 0;
    const arc = (r,sw,to) => ' A '+r+' '+r+' 0 '+big+' '+sw+' '+point(r,to).join(' ');
    const outerEdge = 'M '+point(outer,startAngle).join(' ')+arc(outer,1,endAngle);
    if (!inner) return outerEdge+' L 0 0 Z';
    return outerEdge+' L '+point(inner,endAngle).join(' ')+arc(inner,0,startAngle)+' Z';
  }
  function artwork(edition) {
    const paths = [sector(0, 55.5, 36, 72)];
    edition.intervals.forEach((spans, ring) => {
      for (const [a,b] of spans) paths.push(sector(radii[ring]-2.65, radii[ring]+2.65, a,b));
    });
    const marks = Array.from({length: count},(_,i) => {
      const line = 'M '+point(i%6===0 ? 56.0 : 57.7,i*5).join(' ')+' L '+point(59,i*5).join(' ');
      return '<path d="'+line+'"/>';
    }).join('');
    return '<circle r="59.85" fill="white" stroke="black" stroke-width=".3"/>'+
      '<path d="'+paths.join(' ')+'" fill="black"/>'+
      '<g fill="none" stroke="black" stroke-width=".3">'+marks+'</g>'+
      '<path d="M -1.2 -59.1 L 0 -56 L 1.2 -59.1 Z"/>'+
      '<circle r="3" fill="white"/><circle r="1" fill="none" stroke="black" stroke-width=".24"/>';
  }
  function svg(edition) {
    return '<svg xmlns="http://www.w3.org/2000/svg" width="120mm" height="120mm" viewBox="-60 -60 120 120"><title>'+
      edition.name+' · 直径 120 mm</title>'+artwork(edition)+'</svg>';
  }
  const api = {count,radii,wrap,editions,ink,sample,pulseRects,point,artwork,svg};
  if (typeof module !== 'undefined' && module.exports) module.exports=api;
  else root.Inkphase=api;
})(globalThis);
