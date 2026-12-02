"""Create a deterministic offline archive; no third party dependencies."""
import base64
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

root=Path(__file__).resolve().parent
html=(root/'index.html').read_text()
html=html.replace('<link rel="stylesheet" href="style.css">','<style>'+(root/'style.css').read_text()+'</style>')
scripts=[]
for file in ['engine.js','levels.js','app.js']:
    html=html.replace(f'<script defer src="{file}"></script>','')
    scripts.append((root/file).read_text())
html=html.replace('</body>','<script>\n'+'\n'.join(scripts)+'\n</script>\n</body>')
img=base64.b64encode((root/'ribbon.svg').read_bytes()).decode('ascii')
html=html.replace('src="ribbon.svg"',f'src="data:image/svg+xml;base64,{img}"')
out=root/'Halfturn-Courier.zip'
info=ZipInfo('Halfturn-Courier.html',date_time=(2026,12,1,0,0,0))
info.compress_type=ZIP_DEFLATED
with ZipFile(out,'w',compression=ZIP_DEFLATED) as f:
    f.writestr(info,html.encode())
print(f'{out.name}: one standalone HTML, {out.stat().st_size} bytes')
