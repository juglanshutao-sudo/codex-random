// ICU provides extended grapheme boundaries; Python slices by scalar lengths.
const fs = require('node:fs');
const text = fs.readFileSync(0, 'utf8');
const segmenter = new Intl.Segmenter('und', {granularity: 'grapheme'});
const lengths = Array.from(segmenter.segment(text), ({segment}) => [...segment].length);
process.stdout.write(JSON.stringify({icu: process.versions.icu, unicode: process.versions.unicode, lengths}));
