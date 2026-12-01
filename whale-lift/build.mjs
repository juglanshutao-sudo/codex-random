import { readFileSync, writeFileSync } from 'node:fs';

const source = name => readFileSync(new URL('./src/' + name, import.meta.url), 'utf8');
const scripts = ['mechanism.js', 'stage.js', 'chart.js', 'print.js', 'app.js'];
const html = source('page.html')
  .replace('<!--INLINE_STYLE-->', () => '<style>\n' + source('style.css') + '</style>')
  .replace('<!--INLINE_SCRIPT-->', () => scripts.map(name => '<script>\n' + source(name) + '</script>').join('\n'));
writeFileSync(new URL('./index.html', import.meta.url), html);
console.log('Built standalone index.html (' + Buffer.byteLength(html) + ' bytes)');
