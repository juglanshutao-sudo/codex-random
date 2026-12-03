import {staffStep, pitchNumber, validate} from './core.mjs';

// Gregorio's four-line system uses a..m, with the bottom staff line at d.
const positions = 'abcdefghijklm';
const pitchNames = 'CDEFGAB';
const lyricChars = /^[\p{L}\p{M}\p{N},.!?‘’'–-]+$/u;
const titleChars = /^[\p{L}\p{M}\p{N} ,.!?‘’':–()-]+$/u;
function fail(index, msg) { throw Error('Syllable '+(index+1)+' · '+msg); }
function checkTitle(title) {
  if (!titleChars.test(title)) throw Error('GABC title contains unsupported punctuation or markup.');
}
function letter(pitch, clef, index) {
  const l=positions[staffStep(pitch,clef)+3];
  if (!l) fail(index,pitch+' lies outside GABC positions a–m under '+clef+'. Move the clef.');
  return l;
}
function readPitch(l, clef, index) {
  const n=pitchNumber(clef[0]+'4')+positions.indexOf(l)-3-2*(Number(clef[1])-1);
  const p=pitchNames[n%7]+Math.floor(n/7);
  if (!/^[A-G][3-5]$/.test(p)) fail(index,'Pitch '+p+' is outside C3–B5.');
  return p;
}
function checkPair(group,index) {
  if(group.length===2 && Math.abs(pitchNumber(group[0])-pitchNumber(group[1]))>5)
    fail(index,'Gregorio splits pairs wider than five diatonic steps. Enter two separate groups to permit this.');
}

export function toGabc(score, plan) {
  validate(score);
  checkTitle(score.title);
  if(plan.errors.length) throw Error('Expand the line to fit the complete syllable before exporting.');
  let body='('+plan.lines[0].clef.toLowerCase()+') ';
  for(const [k,line] of plan.lines.entries()) {
    const next=plan.lines[k+1];
    for(const {i} of line.cells) {
      const v=score.syllables[i], joined=v.text.endsWith('-');
      const text=joined?v.text.slice(0,-1):v.text;
      if(!lyricChars.test(text) || text.endsWith('-')) fail(i,'Use letters, digits and simple lyric punctuation for GABC.');
      if(joined && i===score.syllables.length-1) fail(i,'A final joining hyphen needs a following syllable.');
      let music=v.groups.map(g=>{
        checkPair(g,i);
        return g.map(p=>letter(p,line.clef,i)).join('');
      }).join('/');
      if(next && i===line.cells.at(-1).i) {
        const upcoming=next.cells[0].i;
        const guide=letter(score.syllables[upcoming].groups[0][0],line.clef,upcoming);
        music+=guide+'+z-';
        if(next.clef!==line.clef)music+=next.clef.toLowerCase();
      }
      body+=text+'('+music+')'+(joined?'':' ');
    }
  }
  return 'name: '+score.title+';\n%%\n'+body+'(::)\n';
}

export function fromGabc(source) {
  const parts=source.replace(/^\uFEFF/,'').split(/^\s*%%\s*$/m);
  if(parts.length!==2) throw Error('GABC needs a header, a %% line and a score.');
  const header=parts[0].trim().match(/^name:\s*([^;\r\n]+);$/);
  if(!header)throw Error('Supported GABC header: one name field. Other headers require full Gregorio.');
  const title=header[1].trim();checkTitle(title);
  const body=parts[1].trim(), opening=body.match(/^\(([cf][1-4])\)\s*/);
  if(!opening)throw Error('Start the score with a four-line C or F clef.');
  const score={format:'custos-desk/1',title,clef:opening[1].toUpperCase(),width:0,syllables:[]};
  let clef=score.clef, pending=null, at=opening[0].length, ended=false;
  const token=/([^()\s]*)\(([^()]*)\)(\s*)/uy;
  while(at<body.length) {
    const i=score.syllables.length;
    token.lastIndex=at;
    const m=token.exec(body);
    if(!m)fail(i,'Unrecognized text or notation at character '+(at+1)+'.');
    at=token.lastIndex;
    const [,text,notes,space]=m;
    if(!text && notes==='::' && at===body.length){ended=true;break;}
    if(!text && /^[cf][1-4]$/.test(notes) && pending && !pending.clef) {
      pending.clef=notes.toUpperCase();continue;
    }
    if(!lyricChars.test(text) || text.endsWith('-'))fail(i,'Unsupported lyric markup or joining hyphen. GABC joins words by adjacency.');
    const music=notes.match(/^([a-m]{1,2}(?:\/[a-m]{1,2})*)(?:(?:([a-m])\+z-|z\+?)([cf][1-4])?)?$/);
    if(!music)fail(i,'Unsupported GABC group, modifier or break. Use single notes, pairs and slash-separated groups.');
    const [,raw,guide,nextClef]=music, outgoing=clef;
    if(pending?.clef)clef=pending.clef;
    const groups=raw.split('/').map(s=>Array.from(s,l=>readPitch(l,clef,i)));
    groups.forEach(g=>checkPair(g,i));
    if(pending?.guide && letter(groups[0][0],outgoing,i)!==pending.guide)
      fail(i,'The written custos disagrees with the next sounding pitch in the preceding clef.');
    score.syllables.push({text:text+(!space && at<body.length && !body.startsWith('(::)',at)?'-':''),groups,
      breakBefore:!!pending,clef:pending?.clef||''});
    pending=raw.length===notes.length?null:{guide,clef:nextClef?.toUpperCase()};
  }
  if(pending)throw Error('The last line break needs a following syllable.');
  if(!ended && !score.syllables.length)throw Error('GABC needs at least one sung syllable.');
  return validate(score);
}
