"use strict";
const ClothProof = (() => {
  const xml = x => String(x).replace(/[<>&"']/g, ch => ({"<":"&lt;",">":"&gt;","&":"&amp;",'"':"&quot;","'":"&apos;"})[ch]);
  const num = x => String(+x.toFixed(7));
  // Each textile tile has a normalized 100 × 100 coordinate frame. The tile
  // matrix maps its vertical period to the measured repeat; a full panel width
  // shifts its right edge by exactly the measured opposite-stitch-line phase.
  function tile(motif) {
    if (motif === "arc") return `
      <rect width="100" height="100" fill="#354a63"/>
      <g fill="none" stroke="#e3d2b5" stroke-width="1.45">
       <path d="M-50 75 Q0 0 50 75 T150 75 M-50 81 Q0 6 50 81 T150 81 M-50 87 Q0 12 50 87 T150 87"/>
       <path d="M-50 25 Q0 -50 50 25 T150 25 M-50 31 Q0 -44 50 31 T150 31 M-50 37 Q0 -38 50 37 T150 37"/></g>
      <g fill="#cc9d77"><circle cx="25" cy="56" r="3"/><circle cx="75" cy="6" r="3"/></g>`;
    return `<rect width="100" height="100" fill="#e4dcc6"/>
      <g fill="none" stroke="#61785e" stroke-width="1.3">
        <path d="M-15 42 C5 47 12 57 25 51 S55 33 69 40 S91 49 106 41 M85 42 C105 47 112 57 125 51"/>
        <path d="M-15 92 C5 97 12 107 25 101 S55 83 69 90 S91 99 106 91 M-15 -8 C5 -3 12 7 25 1 S55 -17 69 -10 S91 -1 106 -9"/>
        <path d="M16 52 Q15 42 8 36 M36 45 Q39 38 39 32 M60 38 Q62 29 70 26 M82 45 Q86 53 92 55
          M16 2 Q15 -8 8 -14 M36 95 Q39 88 39 82 M60 88 Q62 79 70 76 M82 95 Q86 103 92 105"/>
      </g>
      <g fill="#6e8463"><path d="M10 39 Q0 38 1 30 Q10 31 10 39 M16 47 Q24 39 22 37 Q13 37 16 47
        M36 45 Q24 42 26 35 Q34 35 36 45 M65 32 Q58 25 60 22 Q67 23 65 32 M84 48 Q93 43 96 46 Q94 51 84 48
        M36 95 Q24 92 26 85 Q34 85 36 95 M65 82 Q58 75 60 72 Q67 73 65 82 M84 98 Q93 93 96 96 Q94 101 84 98"/></g>
      <g fill="#ad6849"><circle cx="39" cy="32" r="3.3"/><circle cx="44" cy="30" r="2.2"/><circle cx="70" cy="26" r="2.8"/>
        <circle cx="39" cy="82" r="3.3"/><circle cx="44" cy="80" r="2.2"/><circle cx="70" cy="76" r="2.8"/></g>`;
  }
  function svg(job, plan) {
    const W = job.width, H = job.height, total = W*job.panels;
    const s = Math.max(total / 860, H / 355);
    const margin = 22*s, band = 34*s;
    const width=total + 2*margin, height=H+2*band;
    const defs = [], bodies = [];
    const hung = [...plan.cuts].sort((a,b)=>a.panel-b.panel);
    for (const c of hung) {
      const x = (c.panel-1)*W;
      const cross = 2; // two horizontal tile cycles per stitch-line width
      const dx = W/(cross*100), dy = job.repeat/100, shear = -plan.shift/(cross*100);
      defs.push(`<pattern id="p${c.panel}" width="100" height="100" patternUnits="userSpaceOnUse" patternTransform="matrix(${num(dx)} ${num(shear)} 0 ${num(dy)} 0 ${num(-c.left)})">${tile(job.motif)}</pattern>`);
      bodies.push(`<g transform="translate(${num(x)} 0)"><rect width="${W}" height="${H}" fill="url(#p${c.panel})"/>
        <text x="${W/2}" y="${-8*s}" text-anchor="middle" font-size="${12*s}">P${String(c.panel).padStart(2,"0")}</text>
        </g>`);
    }
    const seams = hung.slice(1).map((c,i)=>`<path d="M${(i+1)*W} 0v${H}" stroke="#2e4034" opacity=".72" stroke-width="${s}" stroke-dasharray="${4*s} ${3*s}"/>`).join("");
    const ruler = Math.min(1000,total);
    return `<svg xmlns="http://www.w3.org/2000/svg" width="${num(width/40)}mm" height="${num(height/40)}mm" viewBox="0 0 ${num(width)} ${num(height)}" role="img" aria-label="Finished face proof for ${xml(job.name)}">
      <title>${xml(job.name)} · finished face · nominal 1:40 at actual size</title>
      <defs>${defs.join("")}</defs><rect width="100%" height="100%" fill="#edf0e7"/>
      <g transform="translate(${num(margin)} ${num(band)})" font-family="Arial,sans-serif" fill="#344335">
      ${bodies.join("")}${seams}<rect width="${total}" height="${H}" fill="none" stroke="#4a5445" stroke-width="${s}"/>
      <path d="M0 ${H+10*s}v${4*s}h${ruler}v${-4*s}" stroke="#374a3d" fill="none" stroke-width="${s}"/>
      <text x="0" y="${H+26*s}" font-size="${10*s}">${ruler} mm</text></g></svg>`;
  }
  return {svg,xml};
})();
if (typeof module === "object" && module.exports) module.exports = ClothProof;
