import json,sys,hashlib,pathlib,shutil,zipfile,posixpath
import xml.etree.ElementTree as ET
d=pathlib.Path(__file__).resolve().parent
p=pathlib.Path(sys.argv[1]).resolve()
out=pathlib.Path(sys.argv[2]).resolve()
pin=json.loads((d/"pin.json").read_text())
out.mkdir()
media={"complete": ("v3-demo",[1,2,3,4,5,9,10,12,13]), "partial":("v1-demo",[1,2,3,11,12,13])}
expect={}
for name,(path,ids) in media.items():
 point=p/"evidence"/path/"draft.epub"
 assert hashlib.sha256(point.read_bytes()).hexdigest()==pin[f"{name}_epub_sha256"], point
 shutil.copyfile(point,out/f"{name}.epub")
 info=json.loads((point.parent/"report.json").read_text())

 expect[name]=[{k:info["segments"][i][k] for k in ("target","text","action","clips")} for i in ids]
 mapping={}
 with zipfile.ZipFile(point) as z:
  for part in z.namelist():
   if not part.endswith(".smil"):
    continue
   for par in ET.fromstring(z.read(part)).findall(".//{*}par"):
    text,audio=par.find("{*}text"),par.find("{*}audio")
    if text is None or audio is None: continue
    target=posixpath.normpath(posixpath.join(posixpath.dirname(part),text.attrib["src"]))
    a=posixpath.normpath(posixpath.join(posixpath.dirname(part),audio.attrib["src"]))
    assert a in z.namelist()
    mapping[target]={"smil":part,"pack_audio":a,"sha256":hashlib.sha256(z.read(a)).hexdigest(),
          "clipBegin":audio.attrib["clipBegin"],"clipEnd":audio.attrib["clipEnd"]}
  for row in expect[name]:
   row["authored_route"]=mapping.get(row["target"])
   assert bool(row["clips"])==bool(row["authored_route"]),row

(out/"snapshots.json").write_text(json.dumps(expect,ensure_ascii=False,indent=2)+"\n")
