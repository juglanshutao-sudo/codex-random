const FerryArt = (function makeArt(){
const outlines=[
 ["M46 29 Q48 38 40 45 Q17 64 33 84 Q55 100 83 84 Q98 62 76 45 Q67 37 70 29 Z","M44 29 H73 V40 L87 47 V85 Q87 90 81 90 H35 Q30 90 30 84 V47 L44 40 Z","M50 29 H67 V42 Q88 47 91 64 Q93 85 71 89 H43 Q23 83 25 65 Q28 48 50 42 Z"],
 ["M31 41 L54 34 L84 40 L93 58 L81 84 L43 88 L25 65 Z","M39 36 H76 L94 60 L78 86 H39 L22 61 Z","M20 39 H96 L83 86 H34 Z"]
];
function icon(port,id,description=""){
 const [shape,mark,seal]=Ferry.attrs(id);
 const symbol=port===0?(mark===0?'<circle cx="46" cy="63" r="3"/><circle cx="59" cy="63" r="3"/><circle cx="72" cy="63" r="3"/>':'<path d="M41 65 Q47 53 56 63 T76 61" fill="none" stroke-width="3.5"/>'):(mark===0?'<path d="M44 66 Q45 54 56 62 Q54 72 44 66 M59 66 Q60 54 71 62 Q70 71 59 66 Z"/>':'<path d="M49 54 V71 M59 54 V71 M69 54 V71 M45 59 H74 M45 66 H74" fill="none" stroke-width="2"/>');
 const cover=port===0?(seal===0?'<circle cx="58" cy="19" r="7"/><path d="M58 26 V30"/>':'<path d="M44 18 H73 V23 H44 Z M58 24 V29"/>'):(seal===0?'<path d="M51 35 Q41 13 58 12 Q74 13 64 35" fill="none"/>':'<path d="M48 20 L68 35 M69 20 L48 35 M46 19 Q50 15 58 25 Q64 13 71 19" fill="none"/>');
 return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 116 102" '+(description?'role="img" aria-label="'+description+'"':'aria-hidden="true"')+'><g stroke="currentColor" stroke-width="2.7" stroke-linecap="round" stroke-linejoin="round"><path d="'+outlines[port][shape]+'" fill="none"/><g fill="currentColor">'+cover+symbol+'</g></g></svg>';
}
function describe(p,id){return Ferry.attrs(id).map((n,k)=>[Ferry.ports[p].forms,Ferry.ports[p].marks,Ferry.ports[p].seals][k][n]).join("、")}
return {icon,describe};
})();
if (typeof module !== "undefined" && module.exports) module.exports = FerryArt;
