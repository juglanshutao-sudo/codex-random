const fs = require('node:fs');
const path = require('node:path');
const core = require('../core.js');
const folder = process.argv[2];
fs.mkdirSync(folder, {recursive: true});
for (const mode of core.MODES) {
  const pcm = core.render(core.defaultBeats(), mode);
  fs.writeFileSync(path.join(folder, mode + '.wav'), Buffer.from(core.wav(pcm)));
}
