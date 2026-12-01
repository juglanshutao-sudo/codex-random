const bodies=[
  "M27 16Q23 18 22 29L19 49Q17 59 11 64Q32 75 58 64Q51 57 50 48L47 27Q46 18 42 16Z",
  "M27 16Q19 24 20 41Q20 54 11 64Q34 74 58 64Q49 55 49 40Q50 25 42 16Z",
  "M28 16Q24 19 23 29Q22 43 17 55L11 64Q32 75 58 64L52 54Q47 40 46 28Q45 20 41 16Z"
];
const crests=[
  '<path d="M35 34q-10 2-9 9 7 3 9-9zm0 0q10 2 9 9-7 3-9-9zM35 33v15"/>',
  '<path d="m35 29 3 8 7 2-7 3-3 8-3-8-7-3 7-2z"/>',
  '<path d="m35 30-6 8h4l-7 7h18l-7-7h4zM35 45v4"/>'
];
export function bellArt(bell,id) {
  const hatch=Array.from({length:6},(_,i)=>'<path d="M'+(40+i*.75)+' 23Q'+(42+i*.7)+' 39 '+(44+i*1.4)+' 53"/>').join("");
  return '<svg aria-hidden="true" viewBox="6 0 57 79"><defs><clipPath id="body'+id+'"><path d="'+bodies[id]+'"/></clipPath></defs><g stroke="#283e32" stroke-linejoin="round"><path d="M31 13V7q0-7 4-7t4 7v6" fill="none" stroke="'+bell.light+'" stroke-width="3"/><ellipse cx="35" cy="68" rx="5.8" ry="7.5" fill="'+bell.light+'" stroke-width="1.6"/><path d="'+bodies[id]+'" fill="'+bell.paint+'" stroke-width="1.8"/><g clip-path="url(#body'+id+')" stroke="'+bell.dark+'" fill="none" stroke-width=".65">'+hatch+'</g><path d="M27 17q8 4 15 0l-1-4q-6-2-13 0z" fill="'+bell.light+'" stroke-width="1"/><path d="M23 24q10 4 23 0M20 53q14 5 29 0" fill="none" stroke="'+bell.light+'" stroke-width="1.7"/><path d="M17 58q18 7 35 0l4 4q-22 8-42 0z" fill="'+bell.light+'" stroke="'+bell.dark+'" stroke-width=".9"/><path d="M11 64q23 8 47 0l1 3q-24 9-49 0z" fill="'+bell.dark+'" stroke-width="1.3"/><g fill="'+bell.light+'" stroke="'+bell.dark+'" stroke-width=".9">'+crests[id]+'</g><path d="M26 30l-3 17" stroke="'+bell.light+'" fill="none" stroke-width="2"/></g></svg>';
}
