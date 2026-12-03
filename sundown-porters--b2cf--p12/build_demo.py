"""Bundle the four local ES modules and CSS into one dependency-free HTML file."""
import re
from pathlib import Path

root = Path(__file__).resolve().parent
files = ['engine', 'levels', 'scene', 'app']
modules = []
for name in files:
    original = (root / (name + '.mjs')).read_text()
    exports = re.findall(r'^export (?:const|function) (\w+)', original, re.M)
    source = re.sub(r'^export ', '', original, flags=re.M)
    source = re.sub(r"import (\{[^}]+\}) from '\./(\w+)\.mjs';",
                    r'const \1 = module_\2;', source)
    modules.append('const module_' + name + ' = (() => {\n' + source +
                   '\nreturn {' + ','.join(exports) + '};\n})();')
html = (root / 'index.html').read_text()
html = html.replace('<link rel="stylesheet" href="style.css">',
                    '<style>\n' + (root / 'style.css').read_text() + '</style>')
html = html.replace('<script type="module" src="app.mjs"></script>',
                    '<script>\n"use strict";\n' + '\n'.join(modules) + '\n</script>')
(root / 'demo.html').write_text(html)
