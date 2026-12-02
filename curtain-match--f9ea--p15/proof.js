"use strict";
const ClothProof = (() => {
  const xml = x => String(x).replace(/[<>&"']/g, ch => ({"<":"&lt;",">":"&gt;","&":"&amp;",'"':"&quot;","'":"&apos;"})[ch]);
  const num = x => String(+x.toFixed(7));
  // Each textile tile has a normalized 100 × 100 coordinate frame. The tile
  // matrix maps its vertical period to the measured repeat; a full panel width
  // shifts its right edge by exactly the measured opposite-stitch-line phase.
  function tile(motif) {
    function wave(y, amplitude) {
      return `M0 ${y} C16 ${y-amplitude} 34 ${y-amplitude} 50 ${y} S84 ${y+amplitude} 100 ${y}`;
    }
    if (motif === "arc") {
      const waves = [21,26,31,71,76,81].map(y => `<path d="${wave(y,19)}"/>`).join("");
      return `<rect width="100" height="100" fill="#354a63"/><g fill="none" stroke="#e3d2b5" stroke-width="1.45">${waves}</g>
        <g fill="#cc9d77"><circle cx="25" cy="43" r="3"/><circle cx="75" cy="49" r="2"/></g>`;
    }
    // Position stems and leaves strictly within a repeating tile. Tangents and
    // heights of the vine agree at x=0 and x=100, including the tile boundary.
    const foliage = `<path d="${wave(24,13)}" fill="none" stroke="#61785e" stroke-width="1.7"/>
      <g stroke="#61785e" stroke-width="1.1" fill="none"><path d="M15 16 Q15 10 10 8 M35 16 Q41 20 45 24 M55 26 Q59 20 70 15 M75 34 Q79 39 87 41"/></g>
      <g fill="#6e8463"><path d="M12 11 Q4 11 3 4 Q10 3 12 11 M15 16 Q15 7 21 6 Q23 13 15 16 M36 17 Q32 24 39 28 Q42 22 36 17 M60 21 Q53 17 54 12 Q60 13 60 21 M79 37 Q85 32 89 34 Q87 39 79 37"/></g>
      <g fill="#ad6849"><circle cx="46" cy="24" r="3.2"/><circle cx="50" cy="22" r="2"/><circle cx="70" cy="15" r="3"/></g>`;
    return `<rect width="100" height="100" fill="#e4dcc6"/>${foliage}<g transform="translate(0 50)">${foliage}<g fill="#9c5038"><circle cx="66" cy="17" r="4"/><circle cx="70" cy="12" r="3.1"/><circle cx="74" cy="16" r="3.3"/></g></g>`;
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
        <text x="${W/2}" y="${-8*s}" text-anchor="middle" font-size="${17*s}">P${String(c.panel).padStart(2,"0")}</text>
        </g>`);
    }
    const seams = hung.slice(1).map((c,i)=>`<path d="M${(i+1)*W} 0v${H}" stroke="${plan.seams[i].difference ? "#b13220" : "#2e4034"}" opacity=".85" stroke-width="${(plan.seams[i].difference?4:1.75)*s}" stroke-dasharray="${5*s} ${3*s}"/>`).join("");
    const ruler = Math.min(1000,total);
    const auditLabel = "ok" in plan ? (plan.ok ? " · chalk marks pass" : " · chalk mark conflict") : "";
    return `<svg xmlns="http://www.w3.org/2000/svg" width="${num(width/40)}mm" height="${num(height/40)}mm" viewBox="0 0 ${num(width)} ${num(height)}" role="img" aria-label="Finished face proof for ${xml(job.name)}">
      <title>${xml(job.name)} · finished face · nominal 1:40 at actual size${auditLabel}</title>
      <defs>${defs.join("")}</defs><rect width="100%" height="100%" fill="#edf0e7"/>
      <g transform="translate(${num(margin)} ${num(band)})" font-family="Arial,sans-serif" fill="#344335">
      ${bodies.join("")}${seams}<rect width="${total}" height="${H}" fill="none" stroke="#4a5445" stroke-width="${s}"/>
      <path d="M0 ${H+10*s}v${4*s}h${ruler}v${-4*s}" stroke="#374a3d" fill="none" stroke-width="${s}"/>
      <text x="0" y="${H+26*s}" font-size="${10*s}">${ruler} mm</text><text x="${total}" y="${H+26*s}" text-anchor="end" font-size="${12*s}">${auditLabel.slice(3)}</text></g></svg>`;
  }
  return {svg,xml};
})();
if (typeof module === "object" && module.exports) module.exports = ClothProof;
