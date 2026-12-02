(function (root) {
  "use strict";
  const E = typeof module === "undefined" ? root.Etch : require("./engine.js");
  const titles={confluence:"Confluence",gyre:"Countercurrent",shear:"Drift"};
  function render(raw,lines) {
    const s=E.edition(raw), [,dark,light]=E.inks[s.ink];
    const serial=String(s.seed).padStart(4,"0");
    function group(warm) {
      const color=warm?light:dark;
      const marks=lines.filter(l=>l.warm===warm).map(l=>{
        const points=l.points.map(p=>p.map(v=>v.toFixed(2)).join(",")).join(" ");
        return '<polyline points="'+points+'" stroke-width="'+l.width.toFixed(2)+'"/>';
      }).join("");
      return '<g id="'+(warm?"accent":"key")+'" stroke="'+color+'" fill="none" stroke-linecap="round" stroke-linejoin="round">'+marks+'</g>';
    }
    return `<svg xmlns="http://www.w3.org/2000/svg" width="240mm" height="170mm" viewBox="0 0 768 544" role="img" aria-labelledby="print-title">
<title id="print-title">${E.fields[s.field]} · 版号 ${serial}</title>
<metadata id="current-etch-edition">${JSON.stringify(s)}</metadata>
<rect width="768" height="544" fill="#f6efdd"/>
<g fill="${dark}" font-family="monospace" font-size="11"><text x="40" y="40" letter-spacing="1.3">CURRENT ETCH  /  FIELD STUDIES</text><text x="728" y="40" text-anchor="end">PLATE Nº ${serial}</text></g>
<g transform="translate(44 62)"><g id="disc" fill="${light}"><circle cx="495" cy="76" r="57"/></g>${group(false)}${group(true)}</g>
<path d="M40 428H728" stroke="${dark}" stroke-opacity=".65"/>
<text x="38" y="487" fill="${dark}" font-family="Georgia,serif" font-style="italic" font-size="49">${titles[s.field]}</text>
<text x="41" y="510" fill="${dark}" font-size="10" font-family="monospace" letter-spacing="1">A STUDY IN VECTOR FLOW</text>
<g fill="${dark}" font-family="monospace" font-size="11" text-anchor="end"><text x="728" y="478">ED. ${serial}</text><text x="728" y="501">${lines.length} STREAMLINES</text></g>
</svg>`;
  }
  if(typeof module!=="undefined" && module.exports) module.exports={titles,render};
  else root.Plate={titles,render};
})(globalThis);
