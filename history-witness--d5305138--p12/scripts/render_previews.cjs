// Optional preview generation: npm install sharp, then node scripts/render_previews.cjs.
// Core CLI and SVG export have zero dependencies. A runtime module directory may
// be supplied through CODEX_PRIMARY_RUNTIME_NODE_MODULES in the development host.
const path = require('node:path');
const fs = require('node:fs');
let sharp;
try { sharp = require('sharp'); }
catch { sharp = require(path.join(process.env.CODEX_PRIMARY_RUNTIME_NODE_MODULES || '', 'sharp')); }
const root = path.resolve(__dirname, '..');
async function main() {
  for (const name of ['overlap-register', 'pending-observed', 'atomic-torn-read', 'cas-racy']) {
    const source = path.join(root, 'artifacts', 'demo', name + '.svg');
    const output = path.join(root, 'artifacts', name + '.preview.png');
    await sharp(fs.readFileSync(source), {density: 120}).resize({width: 1240}).png().toFile(output);
    process.stdout.write(output + '\n');
  }
}
main().catch(e => { process.stderr.write(String(e) + '\n'); process.exitCode = 1; });
