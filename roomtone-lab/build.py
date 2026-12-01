"""Pack the local application for a single-file, offline download."""
from pathlib import Path
import re

root = Path(__file__).resolve().parent
page = (root / "index.html").read_text(encoding="utf-8")
page = page.replace('<link rel="stylesheet" href="style.css">',
                    '<style>\n' + (root / "style.css").read_text(encoding="utf-8") + '\n</style>')

def inline(match):
    source = (root / match[1]).read_text(encoding="utf-8")
    return '<script>\n' + source + '\n</script>'

output = root / "Roomtone.html"
output.write_text(re.sub(r'<script src="([\w-]+\.js)"></script>', inline, page), encoding="utf-8")
print(output.name, output.stat().st_size, "bytes")
