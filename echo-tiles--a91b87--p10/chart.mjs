import {coord} from './engine.mjs';

export function mapSVG(chart, state, trail=null) {
  const prefix=trail?'replay':'live';
  const u=24, offsetX=17, offsetY=16;
  const width=chart.cols*u+offsetX+2, height=chart.rows.length*u+offsetY+2;
  const parts=[`<svg role="img" aria-labelledby="${prefix}-title ${prefix}-desc" viewBox="0 0 ${width} ${height}">
    <title id="${prefix}-title">${chart.title} floor plan</title><desc id="${prefix}-desc">Possible locations: ${state.candidates.map(id=>coord(chart,id)).join(', ')}. Exit at ${coord(chart,chart.exit)}. ${trail?'Recorded position '+coord(chart,state.pos)+'.':'Text map in field guide.'}</desc>
    <defs><pattern id="${prefix}-rock" width="7" height="7" patternUnits="userSpaceOnUse"><rect width="7" height="7" fill="#31483d"/><path d="M-2 2l4-4M0 7l7-7M5 9l4-4" stroke="#4c5f50" stroke-width=".7"/></pattern></defs>`];
  for(let x=0;x<chart.cols;x++) parts.push(`<text x="${offsetX+(x+.5)*u}" y="10" text-anchor="middle" font-family="monospace" font-size="10" fill="#4b6051">${String.fromCharCode(65+x)}</text>`);
  for(let y=0;y<chart.rows.length;y++) parts.push(`<text x="6" y="${offsetY+(y+.5)*u+3}" text-anchor="middle" font-family="monospace" font-size="10" fill="#4b6051">${y+1}</text>`);
  for(let id=0;id<chart.cells.length;id++) {
    const x=offsetX+id%chart.cols*u,y=offsetY+Math.floor(id/chart.cols)*u, cx=x+u/2,cy=y+u/2;
    if(chart.cells[id]==='#') parts.push(`<rect x="${x}" y="${y}" width="24.1" height="24.1" fill="url(#${prefix}-rock)"/>`);
    else if(id===chart.exit) parts.push(`<rect x="${x}" y="${y}" width="24" height="24" fill="#ae4a30"/><path d="M${cx-5} ${cy-5}l10 10m0-10l-10 10" stroke="#fff2d1" stroke-width="2.5"/>`);
    else parts.push(`<rect x="${x}" y="${y}" width="24" height="24" fill="#e3e7d3" stroke="#aab8a3" stroke-width=".85"/>`);
    if(state.candidates.includes(id) && id!==chart.exit) {
      parts.push(`<circle cx="${cx}" cy="${cy}" r="5" stroke="#304f3f" fill="#718c77" stroke-width="1.4"/>`);
      if(state.candidates.length===1 || (state.status==='lost' && state.pos===id)) parts.push(`<circle cx="${cx}" cy="${cy}" r="9" fill="none" stroke="#38503e" stroke-width="1.5"/>`);
    }
  }
  if(trail) {
    const point=id=>[offsetX+(id%chart.cols+.5)*u,offsetY+(Math.floor(id/chart.cols)+.5)*u];
    const points=trail.map(id=>point(id).join(',')).join(' ');
    const [cx,cy]=point(state.pos);
    parts.push(`<polyline points="${points}" fill="none" stroke="#b54a27" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round"/>`);
    parts.push(`<circle cx="${cx}" cy="${cy}" r="8.6" fill="none" stroke="#fff2d1" stroke-width="3.6"/><circle cx="${cx}" cy="${cy}" r="8.6" fill="none" stroke="#a33e1e" stroke-width="2"/>`);
  }
  parts.push('</svg>');
  return parts.join('');
}
