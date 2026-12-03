import { staffStep, pitchNumber } from './core.mjs';
export const esc = t => String(t).replace(/[&<>"']/g, ch => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&apos;'}[ch]));
const black = '#242621', red = '#aa4e3f';
function ledger(x,step,base) {
  let path = '';
  for(let j=8; j<=step; j+=2) path += 'M'+(x-8)+' '+(base-j*6)+'h16';
  for(let j=-2; j>=step; j-=2) path += 'M'+(x-8)+' '+(base-j*6)+'h16';
  return path ? '<path d="'+path+'" stroke="'+red+'" fill="none"/>' : '';
}
function clefMark(c, base) {
  const y=base-(Number(c[1])-1)*12;
  const cshape='M-3 -11 Q0 -7 6 -9 L6 -3 Q1 -2 -3 -6 Z M-3 11 Q0 7 6 9 L6 3 Q1 2 -3 6 Z M-4 -9 H-1 V9 H-4 Z';
  const fshape='M-8 -13 Q-4 -10 -1 -12 V-5 L-5 -4 V7 H-7 V-4 L-8 -5 Z M1 -7 Q4 -4 8 -5 V-1 Q3 0 1 -3 Z M1 3 Q4 2 8 1 V6 Q3 9 1 6 Z';
  return '<g transform="translate(28 '+y+')" fill="'+black+'"><title>'+c+'</title><path d="'+(c[0]==='C'?cshape:fshape)+'"/></g>';
}
function titleRows(title, width, measure) {
  const segments = globalThis.Intl?.Segmenter
    ? Array.from(new Intl.Segmenter(undefined, {granularity:'grapheme'}).segment(title), s=>s.segment)
    : Array.from(title);
  const rows = [];
  let line = '';
  for (const unit of segments) {
    if (line && measure(line + unit) > width) {
      const space = line.lastIndexOf(' ');
      if (space > 0) {
        rows.push(line.slice(0,space+1));
        line = line.slice(space+1);
      } else { rows.push(line); line = ''; }
    }
    line += unit;
  }
  if (line) rows.push(line);
  return rows;
}
export function engrave(score, plan, interactive=false, selected=-1,
                        measure=t=>Array.from(t).length*25) {
 const bits=[], w=plan.width, available=w-30;
 const rows=interactive?[]:titleRows(score.title,available,measure);
 const head=interactive?0:25+30*rows.length, h=plan.height+head;
 bits.push('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 '+w+' '+h+'" width="'+w+'" height="'+h+'" role="'+(interactive?'group':'img')+'" aria-label="'+esc(score.title)+'"><title>'+esc(score.title)+'</title>');
 if(!interactive) {
   bits.push('<text xml:space="preserve" font-family="Georgia, serif" font-size="25" fill="'+black+'">');
   rows.forEach((row,i)=>{
     const length=Math.max(0.1,Math.min(available,measure(row)));
     bits.push('<tspan x="14" y="'+(32+30*i)+'" textLength="'+length+'" lengthAdjust="spacingAndGlyphs">'+esc(row)+'</tspan>');
   });
   bits.push('</text>');
 }
 bits.push('<g transform="translate(0 '+head+')">');
 for(const l of plan.lines) {
   for(const c of l.cells) {
     if(interactive) bits.push('<rect class="halo" data-halo="'+c.i+'" x="'+(c.x-c.full/2+2)+'" y="'+l.top+'" width="'+(c.full-4)+'" height="'+(l.bottom-l.top)+'" rx="3" fill="'+(c.i===selected?'#dbe8df':'transparent')+'"/>');
   }
   const right=l.drawWidth-14;
   for(let j=0;j<4;j++) bits.push('<path d="M14 '+(l.base-j*12)+' H'+right+'" stroke="'+red+'" stroke-width="1.3"/>');
   bits.push(clefMark(l.clef,l.base));
   for(const c of l.cells) {
     const v=score.syllables[c.i];
     bits.push('<g data-cell="'+c.i+'"'+(interactive?' role="button" tabindex="'+(c.i===selected?'0':'-1')+'" aria-label="'+esc(v.text+' · '+v.groups.map(g=>g.join(' to ')).join(', '))+'"':'')+'>');
     if(interactive) bits.push('<rect x="'+(c.x-c.full/2+2)+'" y="'+l.top+'" width="'+(c.full-4)+'" height="'+(l.bottom-l.top)+'" fill="transparent"/>');
     v.groups.forEach((g,gi)=>{
       const xs=c.pos[gi].map(o=>c.x-c.noteWidth/2+5.5+o);
       const steps=g.map(p=>staffStep(p,l.clef)), ys=steps.map(s=>l.base-6*s);
       for(let n=0;n<g.length;n++) bits.push(ledger(xs[n],steps[n],l.base));
       const rising=g.length===2 && pitchNumber(g[1])>pitchNumber(g[0]);
       if(g.length===2) {
         const x=rising?xs[0]+3:xs[0]+4;
         bits.push('<path d="M'+x+' '+ys[0]+' L'+(rising?xs[1]+1:xs[1]-4)+' '+ys[1]+'" fill="none" stroke="'+black+'" stroke-width="2.4"/>');
         if(!rising) bits.push('<path d="M'+(xs[0]-4)+' '+ys[0]+'v15" stroke="'+black+'" stroke-width="1.8"/>');
       }
       xs.forEach((x,n)=>{
         const shape=rising&&n===0?'M-5 -2 Q0 1 5 -3 L5 2 Q0 6 -5 4 Z':'M-5 -3.5 Q0 -5 5 -4 L5 3 Q0 2 -5 4 Z';
         bits.push('<path data-tone="'+c.i+'-'+gi+'-'+n+'" transform="translate('+x+' '+ys[n]+')" fill="'+black+'" d="'+shape+'"/>');
       });
     });
     bits.push('<text x="'+c.x+'" y="'+l.lyric+'" text-anchor="middle" font-family="Georgia, serif" fill="'+black+'" font-size="20">'+esc(v.text)+'</text></g>');
   }
   if(l.guide) {
     const x=right-8, y=l.base-l.guide.step*6;
     bits.push(ledger(x,l.guide.step,l.base),'<g data-guide="'+l.guide.pitch+'" transform="translate('+x+' '+y+')" fill="'+black+'"><title>Next line: '+l.guide.pitch+'</title><path d="M-7 4 L-1 -4 L4 -2 L-2 5 Z M3 -1 H5 V-16 H3 Z"/></g>');
   } else bits.push('<path d="M'+(right-4)+' '+(l.base-36)+'v36 M'+right+' '+(l.base-36)+'v36" stroke="'+black+'" stroke-width="1.4"/>');
 }
 bits.push('</g></svg>');
 return bits.join('');
}
