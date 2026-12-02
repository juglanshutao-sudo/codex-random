const runeForms=[
  '<circle cx="12" cy="12" r="4" fill="currentColor" stroke="none"/><path d="M12 2v3m0 14v3M2 12h3m14 0h3M5 5l2 2m10 10 2 2M5 19l2-2M17 7l2-2"/>',
  '<path fill="currentColor" stroke="none" d="M3 20C3 10 8 3 21 3c0 12-7 18-15 16l-3 3z"/><path d="m7 16 8-8" stroke="var(--cut,white)" stroke-width="1.5"/>',
  '<path d="M2 9q3-4 6 0t6 0 6 0M2 16q3-4 6 0t6 0 6 0"/>',
  '<path fill="currentColor" stroke="none" d="M12 2C10 7 4 12 5 16c.6 4 3 6 7 6s7-3 7-7c0-4-5-9-7-13z"/><path stroke="var(--cut,white)" d="M9 15q0 3 2 3" stroke-width="1.7"/>'
];
export function rune(i, size=19) {
  if(i===null) return '<span class="any" aria-label="any rune">·</span>';
  return '<svg aria-hidden="true" width="'+size+'" height="'+size+'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">'+runeForms[i]+'</svg>';
}
const iconForms={
  kiln:'<path d="M5 20V9l7-5 7 5v11zM8 20v-6a4 4 0 0 1 8 0v6M4 20h16M10 5V2h4v3"/>',
  turn:'<path d="M18 8a7 7 0 1 0 1 7m-1-7V3m0 5h-5"/>',
  flip:'<path d="M12 3v2m0 3v2m0 3v2m0 3v3M3 17l6-11v11zm18 0L15 6v11z"/>',
  hint:'<path d="M9 17v-1c0-2-3-3-3-7a6 6 0 1 1 12 0c0 4-3 5-3 7v1zm1 3h4"/>',
  undo:'<path d="M4 9h10a6 6 0 0 1 0 12m-10-12 5-5m-5 5 5 5"/>',
  guide:'<path d="M3 5q5-2 9 1 4-3 9-1v13q-5-2-9 1-4-3-9-1zM12 6v13"/>',
  shelves:'<rect x="3" y="4" width="7" height="7" rx="1"/><rect x="14" y="4" width="7" height="7" rx="1"/><rect x="3" y="15" width="7" height="5" rx="1"/><rect x="14" y="15" width="7" height="5" rx="1"/>',
  check:'<path d="m5 12 4 4L19 6"/>',close:'<path d="m6 6 12 12M18 6 6 18"/>',
  arrow:'<path d="M4 12h16m-6-6 6 6-6 6"/>',restart:'<path d="M4 10a8 8 0 1 1 2 8m-2-8V4m0 6h6"/>',
  star:'<path d="m12 2 3 6 7 1-5 5 1 7-6-3-6 3 1-7-5-5 7-1z"/>'
};
export function icon(name,size=18) {
  return '<svg aria-hidden="true" width="'+size+'" height="'+size+'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">'+iconForms[name]+'</svg>';
}
const ring=(count,body,offset=0)=>Array.from({length:count},(_,i)=>'<g transform="rotate('+(offset+360*i/count)+' 50 50)">'+body+'</g>').join('');
const petals=(count,fat,tip,offset=0)=>ring(count,'<path d="M50 49Q'+(50-fat)+' 39 50 '+tip+'Q'+(50+fat)+' 39 50 49Z"/><path d="M50 46v-'+(43-tip)+'" stroke="var(--paper)" stroke-width="1.3"/>',offset);
const dots=ring(12,'<circle cx="50" cy="27.3" r="1"/>');
const motifs=[
  petals(8,11,23)+petals(8,5,34,22.5),
  ring(4,'<path d="M49 51Q31 45 28 29q16 2 23 21z"/><path d="m47 47-13-12" stroke="var(--paper)" stroke-width="1.5"/>')+petals(4,6,29),
  ring(4,'<path d="M51 52q-17 0-18-16 13-1 16 8-11-17 4-21 7 15-3 20l11-7q6 15-10 16z"/>'),
  ring(8,'<path d="m50 23 5 12-5 9-5-9z"/><circle cx="50" cy="33" r="2" fill="var(--paper)"/>')+petals(8,5,38,22.5),
  petals(6,15,24)+petals(6,6,37,30),
  ring(4,'<path d="M50 50V28m0 13q-12-1-12-11 9 1 12 10m0-5q10 0 12-10-11 1-12 9" fill="none" stroke="currentColor" stroke-width="3.5"/>')+dots,
  ring(4,'<path d="M50 49 35 34l1 13-8-10-1-11 11 1 10 9-13-2 15 15z"/>')+petals(4,6,29),
  petals(10,7,24)+dots,
  ring(6,'<path d="M50 48q-12-6-6-18 1 5 7 7 9 4-1 11z"/><circle cx="52" cy="28" r="2"/>')
];
export function decoration(i,pose) {
  const corner='<path d="M5 17V5h12M8 12V8h4" fill="none" stroke="currentColor" stroke-width="1"/><path d="M11 18q0-6 8-7-1 7-8 7z"/>';
  return '<svg class="ceramic" aria-hidden="true" viewBox="0 0 100 100"><g opacity=".55">'+ring(4,corner)+'</g><g fill="currentColor" transform="rotate('+(pose%4*90)+' 50 50)'+(pose>=4?' translate(100 0) scale(-1 1)':'')+'">'+motifs[i]+'<circle cx="50" cy="50" r="4.7" fill="var(--paper)"/><circle cx="50" cy="50" r="2.7"/></g></svg>';
}
