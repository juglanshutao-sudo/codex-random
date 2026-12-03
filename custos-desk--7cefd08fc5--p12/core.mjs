const letters = 'CDEFGAB';
const semitones = [0, 2, 4, 5, 7, 9, 11];
export const clefs = ['C1','C2','C3','C4','F1','F2','F3','F4'];
export function pitchNumber(p) { return 7 * Number(p[1]) + letters.indexOf(p[0]); }
export function midi(p) { return 12 * (Number(p[1]) + 1) + semitones[letters.indexOf(p[0])]; }
export function staffStep(p, c) {
  return pitchNumber(p) - pitchNumber(c[0] + '4') + 2 * (Number(c[1]) - 1);
}
export function parseGroups(s) {
  if (!s.trim()) throw Error('Enter at least one note group.');
  return s.toUpperCase().trim().split(/\s+/).map(g => g.split('-'));
}
export function validate(s) {
  if (!s || s.format !== 'custos-desk/1') throw Error('Expected a Custos Desk version 1 score.');
  if (typeof s.title !== 'string' || !s.title.trim() || s.title.length > 90) throw Error('Use a title of 1–90 characters.');
  if (!Array.isArray(s.syllables) || !s.syllables.length || s.syllables.length > 128) throw Error('Use 1–128 syllables.');
  if (!clefs.includes(s.clef)) throw Error('Choose a C or F clef on lines 1–4.');
  if (!Number.isInteger(s.width) || (s.width !== 0 && (s.width < 200 || s.width > 960))) throw Error('Line width must be Auto (0) or 200–960.');
  s.syllables.forEach((v, i) => {
    const fail = msg => { throw Error('Syllable ' + (i+1) + ' · ' + msg); };
    if (!v || typeof v.text !== 'string' || !v.text.trim() || v.text.length > 50 || /[\x00-\x1F\x7F]/.test(v.text)) fail('Use 1–50 printable characters.');
    if (typeof v.breakBefore !== 'boolean' || (v.clef !== '' && !clefs.includes(v.clef))) fail('Invalid line or clef setting.');
    if (!Array.isArray(v.groups) || !v.groups.length || v.groups.length > 12) fail('Use 1–12 groups.');
    for (const g of v.groups) {
      if (!Array.isArray(g) || !g.length || g.length > 2 || !g.every(p => typeof p === 'string' && /^[A-G][3-5]$/.test(p))) fail('Use single notes or pairs, from C3 to B5.');
      if (g.length === 2 && g[0] === g[1]) fail('Write repeated notes as separate groups.');
    }
  });
  return s;
}
export function events(s) {
  return s.syllables.flatMap((v, si) => v.groups.flatMap((g, gi) => g.map((pitch, ni) =>
    ({pitch, midi:midi(pitch), si, gi, ni}))));
}
export function offsets(groups) {
  let x = 0;
  return groups.map(g => {
    const pos = g.map((p, i) => x + (i ? (pitchNumber(p)>pitchNumber(g[0]) ? 2 : 11) : 0));
    x = pos.at(-1) + 20;
    return pos;
  });
}
export function layout(score, width, measure = t => Array.from(t).length * 13) {
  validate(score);
  const lines = [], errors = [], left = 49, margin = 14;
  let line, clef = score.clef;
  const start = () => { line = {clef, cells:[], used:0, guide:null}; lines.push(line); };
  score.syllables.forEach((v, i) => {
    const newClef = v.clef && v.clef !== clef;
    if (v.clef) clef = v.clef;
    if (!line || (line.cells.length && (v.breakBefore || newClef))) start();
    const pos = offsets(v.groups);
    const noteWidth = pos.at(-1).at(-1) + 11;
    const cellWidth = Math.ceil(Math.max(38, noteWidth, measure(v.text)) + 18);
    const remaining = i < score.syllables.length - 1 ? 27 : 10;
    if (line.cells.length && left + line.used + cellWidth + remaining + margin > width) start();
    if (left + cellWidth + remaining + margin > width) errors.push({index:i, needed:left + cellWidth + remaining + margin});
    line.cells.push({i, width:cellWidth, pos, noteWidth});
    line.used += cellWidth;
  });
  let y = 12;
  lines.forEach((l, k) => {
    const next = lines[k+1];
    if (next) {
      const pitch = score.syllables[next.cells[0].i].groups[0][0];
      l.guide = {pitch, step:staffStep(pitch, l.clef)};
    }
    const allSteps = l.cells.flatMap(c => score.syllables[c.i].groups.flat().map(p=>staffStep(p,l.clef)));
    if(l.guide) allSteps.push(l.guide.step);
    const upper = Math.max(6,...allSteps), lower = Math.min(0,...allSteps);
    l.top = y;
    l.base = y + upper*6 + 17;
    l.lyric = l.base - lower*6 + 30;
    l.bottom = l.lyric + 14;
    l.drawWidth = Math.max(width, left + l.used + (l.guide ? 27 : 10) + margin);
    let x = left;
    const gap = Math.max(0,l.drawWidth-left-l.used-margin-(l.guide ? 27 : 10)) / l.cells.length;
    for(const c of l.cells) { c.x = x + (c.width + gap)/2; c.full = c.width + gap; x += c.full; }
    y = l.bottom + 17;
  });
  return {lines, width:Math.max(width,...lines.map(l=>l.drawWidth)), height:y, errors};
}
