'use strict';

// A minima is the shared integer clock. Only explicit two-sign groups modify it.
const LETTERS = { C: 0, D: 2, E: 4, F: 5, G: 7, A: 9, B: 11 };
const SHARPS = ['C','C#','D','D#','E','F','F#','G','G#','A','A#','B'];
const FORMS = ['m', 's', 'b'];
const fail = message => { throw new Error(message); };
const integer = (n, lo, hi) => Number.isSafeInteger(n) && n >= lo && n <= hi;
const name = key => SHARPS[key % 12] + (Math.floor(key / 12) - 1);
const copy = score => JSON.parse(JSON.stringify(score));

function noteToken(token) {
  const m = /^([A-G])([#b]?)(-?\d)\/([bsm])$/i.exec(token);
  if (!m) fail('Expected pitch/form, for example Bb3/s, D4/m or F#4/b.');
  const key = (Number(m[3]) + 1) * 12 + LETTERS[m[1].toUpperCase()]
    + (m[2] === '#' ? 1 : m[2] ? -1 : 0);
  if (!integer(key, 0, 127)) fail('Pitch is outside MIDI 0..127.');
  return { key, form: m[4].toLowerCase() };
}

function fresh() {
  return { version: 1, title: 'Untitled', bpm: 168, nextId: 1,
    voices: [{tempus: 3, prolatio: 2, transpose: 0}, {tempus: 2, prolatio: 3, transpose: -7}],
    notes: [], groups: [], lock: null };
}

function parse(source, settings) {
  if (typeof source !== 'string') fail('Source must be a line of pitch/form tokens.');
  const score = fresh();
  if (settings) {
    score.voices = copy(settings.voices);
    score.title = settings.title;
    score.bpm = settings.bpm;
  }
  let group = null;
  for (const token of source.match(/\[|\]|[^\s\[\]]+/g) || []) {
    if (token === '[') {
      if (group !== null) fail('Groups cannot nest.');
      group = [];
    } else if (token === ']') {
      if (!group || group.length !== 2) fail('Close a group of exactly two signs.');
      score.groups.push(group);
      group = null;
    } else {
      const id = score.nextId++;
      score.notes.push({ id, ...noteToken(token) });
      if (group) group.push(id);
    }
  }
  if (group) fail('Unclosed group. Add ] or remove [.');
  validate(score);
  return score;
}

function validate(s) {
  if (!s || s.version !== 1 || typeof s.title !== 'string' || s.title.length > 120
    || /[\x00-\x1f\x7f-\x9f]/.test(s.title)) fail('Invalid score version or title.');
  if (!integer(s.bpm, 30, 300)) fail('Tempo must be an integer from 30 to 300 minima/min.');
  if (!Array.isArray(s.voices) || s.voices.length !== 2) fail('Two voices are required.');
  for (const v of s.voices) {
    if (!v || ![2,3].includes(v.tempus) || ![2,3].includes(v.prolatio)
      || !integer(v.transpose, -48, 48)) fail('Expected binary/ternary marks and transpose -48..48.');
  }
  if (!Array.isArray(s.notes) || !integer(s.notes.length, 1, 256)) fail('Use 1..256 source signs.');
  const ids = new Map();
  s.notes.forEach((n, index) => {
    if (!n || !integer(n.id, 1, 999999999) || ids.has(n.id) || !FORMS.includes(n.form)
      || !integer(n.key, 0, 127)) fail('Invalid or duplicate source sign.');
    if (s.voices.some(v => !integer(n.key + v.transpose, 0, 127))) fail('Transposition exceeds MIDI range.');
    ids.set(n.id, index);
  });
  if (!integer(s.nextId, Math.max(...ids.keys()) + 1, 1000000000)) fail('Invalid next source ID.');
  if (!Array.isArray(s.groups)) fail('Expected a list of groups.');
  const used = new Set();
  for (const g of s.groups) {
    if (!Array.isArray(g) || g.length !== 2 || !g.every(id => ids.has(id) && !used.has(id))
      || ids.get(g[1]) !== ids.get(g[0]) + 1) fail('Groups must be adjacent disjoint pairs.');
    const forms = g.map(id => s.notes[ids.get(id)].form).join('');
    if (!['bs','sb','sm','ms','ss','mm'].includes(forms)) fail('Allowed pair forms: bs sb sm ms ss mm.');
    g.forEach(id => used.add(id));
  }
  if (s.lock !== null && (!Array.isArray(s.lock) || s.lock.length !== 2 ||
    !s.lock.every(id => ids.has(id)))) fail('A lock needs two existing source IDs.');
  return s;
}

function readVoice(score, v) {
  const normal = { m: 1, s: v.prolatio, b: v.prolatio * v.tempus };
  const divisions = { s: v.prolatio, b: v.tempus };
  const readings = score.notes.map(n => ({
    id: n.id, form: n.form, key: n.key + v.transpose, duration: normal[n.form],
    rule: 'plain', reason: n.form === 'b' ? 'T*P='+v.tempus+'*'+v.prolatio
      : n.form === 's' ? 'P='+v.prolatio : 'shared minima=1'
  }));
  const byId = new Map(readings.map(r => [r.id,r]));
  for (const g of score.groups) {
    const [l,r] = g.map(id => byId.get(id));
    const pair = '['+g.join(',')+'] ';
    if (l.form === r.form) {
      const upper = l.form === 'm' ? 's' : 'b';
      const division = divisions[upper];
      l.reason += '; '+pair+'first short sign keeps its value';
      if (division === 3) {
        r.duration *= 2;
        r.rule = 'alteration';
        r.reason = pair+'two '+r.form+' under ternary '+upper+'; second = 2*'+normal[r.form];
      } else {
        r.reason += '; '+pair+'binary '+upper+'; no alteration';
      }
    } else {
      const [long, short] = FORMS.indexOf(l.form) > FORMS.indexOf(r.form) ? [l,r] : [r,l];
      short.reason += '; '+pair+'short companion keeps its value';
      if (divisions[long.form] === 3) {
        long.duration -= normal[short.form];
        long.rule = 'imperfection';
        long.reason = pair+'ternary '+long.form+' with '+short.form+'; '+normal[long.form]+'-'+normal[short.form];
      } else {
        long.reason += '; '+pair+'binary '+long.form+'; no imperfection';
      }
    }
  }
  let t = 0;
  return readings.map(r => {
    const start = t;
    t += r.duration;
    return {...r, start, end:t};
  });
}

function analyze(score) {
  validate(score);
  const voices = score.voices.map(v => readVoice(score, v));
  const ends = voices.map(events => events[events.length-1].end);
  const edges = [...new Set(voices.flatMap(events => events.flatMap(e => [e.start,e.end])))].sort((a,b)=>a-b);
  const cursor = [0,0], segments = [];
  for (let i=0; i<edges.length-1; i++) {
    const start = edges[i], end = edges[i+1];
    const sounding = voices.map((events,v) => {
      while (cursor[v] < events.length && events[cursor[v]].end <= start) cursor[v]++;
      return events[cursor[v]] || null;
    });
    const attack = sounding.map(e => Boolean(e && e.start === start));
    const interval = sounding.every(Boolean) ? sounding[0].key - sounding[1].key : null;
    segments.push({start,end,sounding,attack,meet:attack.every(Boolean),interval});
  }
  const meetings = segments.filter(s => s.meet);
  const lock = score.lock && voices.map((events,i) => events.find(e => e.id === score.lock[i]));
  return {voices, ends, segments, meetings, lock};
}

function source(score) {
  const left = new Set(score.groups.map(g=>g[0])), right = new Set(score.groups.map(g=>g[1]));
  return score.notes.map(n => (left.has(n.id)?'[':'')+name(n.key)+'/'+n.form+(right.has(n.id)?']':'')).join(' ');
}

// Each edit is transactional. Validation sees both interpretations before adoption.
function edit(score, words) {
  const [cmd, ...args] = words;
  const s = copy(score);
  const count = n => { if (args.length !== n) fail(cmd+' expects '+n+' argument(s).'); };
  const argInt = a => {
    if (typeof a !== 'string' || !/^-?\d+$/.test(a)) fail('Expected an integer.');
    return Number(a);
  };
  const index = a => {
    const i = s.notes.findIndex(n => n.id === argInt(a));
    if (i < 0) fail('Unknown source ID '+a+'.');
    return i;
  };
  const voice = a => {
    if (!['a','b'].includes((a || '').toLowerCase())) fail('Voice must be A or B.');
    return s.voices[a.toLowerCase()==='a'?0:1];
  };
  switch (cmd) {
    case 'set': { count(2); Object.assign(s.notes[index(args[0])],noteToken(args[1])); break; }
    case 'insert': {
      count(2);
      const after = args[0] === '0' ? -1 : index(args[0]);
      s.notes.splice(after+1,0,{id:s.nextId++, ...noteToken(args[1])}); break;
    }
    case 'cut': {
      count(1); const i = index(args[0]), id = s.notes[i].id;
      if (s.lock && s.lock.includes(id)) fail('Unlock the target before removing its sign.');
      if (s.groups.some(g=>g.includes(id))) fail('Ungroup the sign before cutting it.');
      s.notes.splice(i,1); break;
    }
    case 'group': count(2); s.groups.push(args.map(a=>s.notes[index(a)].id)); break;
    case 'ungroup': {
      count(1); const id = s.notes[index(args[0])].id;
      const i = s.groups.findIndex(g=>g.includes(id));
      if (i < 0) fail('That sign is outside a group.');
      s.groups.splice(i,1); break;
    }
    case 'marks': {
      count(3); const v=voice(args[0]); v.tempus=argInt(args[1]); v.prolatio=argInt(args[2]); break;
    }
    case 'transpose': count(2); voice(args[0]).transpose=argInt(args[1]); break;
    case 'tempo': count(1); s.bpm=argInt(args[0]); break;
    case 'lock': count(2); s.lock=args.map(a=>s.notes[index(a)].id); break;
    case 'unlock': count(0); s.lock=null; break;
    case 'title': s.title=args.join(' '); if (!s.title.trim()) fail('Supply a title.'); break;
    default: fail('Unknown edit: '+cmd);
  }
  return validate(s);
}

module.exports = {parse, validate, analyze, edit, source, name};
