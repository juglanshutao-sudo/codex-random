// Original architectural vignettes. All coordinates are local to the door plate.
const vignettes=[
  '<path d="M-23 6h46M-17 5v-14h34V5M-21-8l21-9 21 9zM-11-16l11-8 11 8M-7 5v-8H7v8M-3-4v8m6-8v8"/>',
  '<path d="M-24 5h48M-20 3v-21h40V3M-19-7h38M-15-16v7m4-7v7m6-8v8m5-5 2 5m5-7v7m4-8v8m4-6v6M-15-5v7m5-7v7m5-7v7m6-8v8m4-7 3 6m6-7v7"/>',
  '<path d="M-25 6h50M-22 5v-12l7-10 15-6 15 6 7 10V5M-22-7h44M-14-17v22m8-22v22m12-22v22m8-22v22M-4 4v-8h8v8"/>',
  '<path d="M-23 5h46M-18 3l-3-22m37 22 4-22M-20-16h40M-18-12h35M-12-12v9m4-9v9m4-9v9m4-9v9m4-9v9m4-9v9m4-9v9M-17-2h34M-10 0l-6 5m26-5 6 5"/>',
  '<path d="M-26 5h52M-22 2h44M-20-1v-9m7 9v-9m7 9v-9m12 9v-9m7 9v-9m7 9v-9M-25-10l25-10 25 10zM-8-19l8-6 8 6M-4 0v-6h8v6"/>',
  '<path d="M-23 1c8-5 12-14 19-17 11-5 22 2 25 12-12-3-18 7-35 7zM-17 0 14-9m-27 11 31-9M-17 5l-3 3m34-13 4 3"/>',
  '<path d="M-23 6h47M-14-9h26c0 10-5 13-13 13s-13-5-13-13ZM12-7c13-4 15 8 0 8M-20 4c8 4 25 5 37 0M-6-15q-4-3 0-7m8 7q-4-3 0-7"/>',
  '<path d="M-25 6h50M-19 5v-12h38V5M-22-7h44M-17-8a17 17 0 0134 0m-26 0q0-12 9-17m0 17v-17m8 17q0-12-8-17m0 0v-3M-5 4v-7h10v7"/>',
  '<path d="M-24 5h48M-21 3v-22h42V3M-17 0v-15h34V0zM-16-1l9-9 8 7 5-5 10 8"/><circle cx="9" cy="-11" r="2"/>'
];
function drawMap(g,selected){
  const x=i=>110+(i%3)*190,y=i=>76+Math.floor(i/3)*125;
  const halls=g.edges.map(([a,b])=>'<path d="M'+x(a)+' '+y(a)+'L'+x(b)+' '+y(b)+'"/>').join("");
  const plates=Palace.all.map(i=>{
    const active=selected===i, shapes=['-61,-36 -54,-43 54,-43 61,-36 61,32 53,40 -53,40 -61,32','-61,-40 61,-40 61,35 56,40 -56,40 -61,35','-58,-41 58,-41 63,-33 63,33 58,40 -58,40 -63,33 -63,-33'];
    return '<g class="room room-'+i+(active?' selected':'')+'" data-room="'+i+'" role="button" tabindex="0" aria-pressed="'+active+'" aria-label="'+Palace.rooms[i]+'，门牌'+g.doors[i]+'" transform="translate('+x(i)+' '+y(i)+')"><polygon class="plate" points="'+shapes[i%3]+'"/><g class="art" transform="translate(0,-9)">'+vignettes[i]+'</g><text class="room-name" y="13">'+Palace.rooms[i]+'</text><text class="door" y="31">Nº '+g.doors[i]+'</text></g>';
  }).join("");
  return '<defs><pattern id="dots" width="9" height="9" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r=".75" fill="#68795e" opacity=".27"/></pattern><pattern id="hatch" width="5" height="5" patternUnits="userSpaceOnUse"><path d="M0 5l5-5" stroke="#65795e" stroke-width=".5" opacity=".3"/></pattern></defs><rect width="600" height="405" fill="url(#dots)"/><path d="M17 36V16h21m524 0h21v20M17 369v20h21m524 0h21v-20" fill="none" stroke="#77816a"/><g fill="url(#hatch)" stroke="#a0a58d" stroke-width="1"><rect x="177" y="125" width="53" height="30" rx="14"/><rect x="367" y="125" width="53" height="30" rx="14"/><rect x="177" y="245" width="53" height="30" rx="14"/><rect x="367" y="245" width="53" height="30" rx="14"/></g><g fill="none" stroke="#415c4c" stroke-width="7">'+halls+'</g><g fill="none" stroke="#c9c7a5" stroke-width="3">'+halls+'</g>'+plates;
}
