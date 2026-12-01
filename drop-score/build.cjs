'use strict';

const fs = require('node:fs');
const path = require('node:path');
const source = path.join(__dirname, 'src');
const read = name => fs.readFileSync(path.join(source, name), 'utf8');
const template = read('template.html');
const standalone = template
  .replace('<link rel="stylesheet" href="style.css">', () => '<style>\n' + read('style.css') + '\n</style>')
  .replace(/<script src="([\w.-]+\.js)"><\/script>/g, (_, name) =>
    '<script>\n' + read(name).replace(/<\/script/gi, '<\\/script') + '\n</script>');
fs.writeFileSync(path.join(__dirname, 'index.html'), standalone);
console.log('Built standalone index.html (' + Buffer.byteLength(standalone) + ' bytes)');
