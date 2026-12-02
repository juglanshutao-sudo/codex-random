// Original vector pieces. The upper face keeps its silhouette, hole and engraved bands
// at every display size. Colours use the same lighting direction across both trays.
export function pieceSVG(id) {
  const red = id & 1;
  const square = id & 2;
  const hollow = id & 4;
  const engraved = id & 8;
  const face = red ? '#cf694c' : '#e7bc66';
  const rim = red ? '#813d32' : '#997039';
  const light = red ? '#e88e69' : '#f6d68f';
  const edge = red ? '#804532' : '#886838';
  const shape = square ? '<rect x="13" y="11" width="50" height="48" rx="7"' : '<ellipse cx="38" cy="35" rx="26" ry="25"';
  const grooves = engraved ? '<path d="M23 49l7-8m4 10 8-9m3 9 8-9" stroke="'+(red ? '#633426' : '#775121')+'" stroke-width="3.6" stroke-linecap="round"/>' : '';
  return '<svg viewBox="0 0 76 76" aria-hidden="true" focusable="false" xmlns="http://www.w3.org/2000/svg"><g transform="translate(1 6)">'+shape+' fill="'+rim+'" stroke="'+edge+'" stroke-width="1.5"/></g>'+shape+' fill="'+face+'" stroke="'+edge+'" stroke-width="1.5"/>'+
    (square ? '<path d="M17 23v-5q0-3 4-3h34"': '<path d="M17 30c2-10 11-16 21-16"')+' fill="none" stroke="'+light+'" stroke-width="2.4" stroke-linecap="round"/>'+grooves+
    (hollow ? '<ellipse cx="38" cy="32" rx="9" ry="8.5" fill="'+rim+'"/><ellipse cx="38" cy="34" rx="7.6" ry="6" fill="#2e4135"/><path d="M31 37q7 6 14-1" fill="none" stroke="'+light+'" stroke-width="1.2"/>' : '')+'</svg>';
}
