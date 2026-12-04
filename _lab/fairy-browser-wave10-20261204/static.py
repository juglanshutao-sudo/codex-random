"""Verify the exact artifact's bytes and standalone structure without executing browser code."""
from html.parser import HTMLParser
from pathlib import Path
import base64,hashlib,json,re,sys
class Audit(HTMLParser):
    def __init__(self):super().__init__();self.urls=[];self.audio=[];self.st=[]
    def handle_starttag(self,tag,attrs):
        attrs=dict(attrs)
        if tag=="audio":self.audio.append(attrs.get("src",""))
        for k in ("src","href","action","srcset","data"):
            if k in attrs:self.urls.append((tag,k,attrs[k]))
root=Path(sys.argv[1])
doc=root/"K17.html"
parser=Audit();raw=doc.read_text();parser.feed(raw)
assert len(parser.audio)==1 and parser.urls==[("audio","src",parser.audio[0])]
assert parser.audio[0].startswith("data:audio/mpeg;base64,")
embedded=base64.b64decode(parser.audio[0].split(",",1)[1],validate=True)
original=(root/"recording/night-shift.mp3").read_bytes()
assert embedded==original
sha=hashlib.sha256(embedded).hexdigest()
assert re.search("audio_sha256:'"+sha+"'",raw)
assert '<title>试听单 K17</title>' in raw and not re.search('night.shift|夜班|BLIND-RUBRIC|https?://',raw,re.I)
print(json.dumps({"audio_sha256":sha,"embedded_bytes":len(embedded),"html_sha256":hashlib.sha256(doc.read_bytes()).hexdigest(),"only_document_resource":"one embedded audio/mpeg data URI","no_title_or_rubric_in_static_entry":True}))
