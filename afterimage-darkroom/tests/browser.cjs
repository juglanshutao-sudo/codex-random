const fs = require('node:fs');

let chromium;
try {
  ({ chromium } = require('playwright'));
} catch (error) {
  if (error.code !== 'MODULE_NOT_FOUND') throw error;
}
const executablePath = [process.env.CHROMIUM_PATH, chromium?.executablePath(), '/usr/bin/chromium']
  .find(file => file && fs.existsSync(file));

module.exports = {
  browserOptions: {
    skip: (!chromium || !executablePath) && 'Requires Playwright and a Chromium installation',
  },
  launch: () => chromium.launch({ executablePath }),
};
