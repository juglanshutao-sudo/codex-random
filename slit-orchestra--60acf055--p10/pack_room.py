"""Pack the master, plates, score and player into one offline HTML edition."""
import base64
import json
import hashlib
import re
import sys
from pathlib import Path
from src.score import NAMES

ROOT=Path(__file__).resolve().parent

def uri(path,kind):
    return 'data:'+kind+';base64,'+base64.b64encode(path.read_bytes()).decode('ascii')

def pack(target):
    template=(ROOT/'index.html').read_text()
    style=(ROOT/'room.css').read_text()
    script=(ROOT/'room.js').read_text()
    release=ROOT/'release'
    template=template.replace('href="release/second-pass.slit.json"', 'href="'+uri(release/'second-pass.slit.json','application/json')+'"')
    wav=uri(release/'slit-orchestra.wav','audio/wav')
    template=template.replace('<link rel="stylesheet" href="room.css">','<style>'+style+'</style>')
    template=template.replace('href="release/folio.pdf"', 'download="folio.pdf" href="'+uri(release/'folio.pdf','application/pdf')+'"')
    template=template.replace('href="release/slit-orchestra.wav" download','href="'+wav+'" download="slit-orchestra.wav"')
    template=template.replace('src="release/slit-orchestra.wav"', '')
    script=script.replace("const master = 'release/slit-orchestra.wav';","const master = document.querySelector('a[download=\"slit-orchestra.wav\"]').href;")
    script=script.replace("const audio = $('audio');","const audio = $('audio'); audio.src = master;")
    plates={n:uri(release/'plates'/(n+'.png'),'image/png') for n in NAMES}
    hashes=[hashlib.sha256((release/'plates'/(name+'.png')).read_bytes()).hexdigest() for name in NAMES]
    script=re.sub(r'const sourceHashes = \[.*?\];','const sourceHashes = '+json.dumps(hashes)+';',script,flags=re.S)
    script=script.replace("image.src = 'release/plates/' + name + '.png';","image.src = "+json.dumps(plates)+"[name];")
    template=template.replace('<script src="room.js"></script>','<script>'+script+'</script>')
    target.write_text(template)
    print(f'{target}   {target.stat().st_size} bytes')

if __name__=='__main__':pack(Path(sys.argv[1]))
