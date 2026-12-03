"""Third-party format interoperability with public downloads. Run at a batch checkout."""
import hashlib, io, json, pathlib, subprocess, sys, tempfile, urllib.request, zipfile
from xml.etree import ElementTree as ET
ROOT=pathlib.Path(sys.argv[1] if len(sys.argv)>1 else ".").resolve()
def fetch(url):
    request=urllib.request.Request(url,headers={"User-Agent":"codex-random audit public-format-interoperability"})
    with urllib.request.urlopen(request,timeout=20) as r:
        data=r.read(16*1024*1024+1)
    assert len(data)<=16*1024*1024,url
    return data
def verify_sfizz(d):
    base="https://raw.githubusercontent.com/sfztools/sfizz/f5c6e29f23b8057867c08e88f5f6ac6738baa30b/tests/TestFiles/SpecificBugs/MeatBassPizz/"
    files={"Programs/pizz.sfz":"2ddb151567bc49fbdbffa2aa27200d3ab7517a27","Samples/pizz/a0_vl4_rr1.wav":"680959f016a007ece090e48501e5db29b2bef962","Samples/pizz/a0_vl4_rr2.wav":"8a5361632c16174197f5caa5fba12d73b51d524d","Samples/pizz/a0_vl4_rr3.wav":"88b7d8185ade1af87e6e50f342e18b7a5acb57e4","Samples/pizz/a0_vl4_rr4.wav":"32a2439f8f2d466007aa19586d2fdd5da995286f"}
    lib=d/"upstream"
    for p,sha in files.items():
        data=fetch(base+p)
        assert hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()==sha,p
        dst=lib/p;dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(data)
    cwd=next(ROOT.glob("*--aab35e--p06"))
    z=d/"moved.zip"
    for args in (["pack",str(lib),"Programs/pizz.sfz",str(z)],["check",str(z)]):
        q=subprocess.run([sys.executable,"sfzpack.py",*args],cwd=cwd,capture_output=True,text=True,check=True)
        print("THIRD-PARTY-P06",q.stdout.strip(),flush=True)
    with zipfile.ZipFile(z) as ar:
        j=json.loads(ar.read("manifest.json"))
    assert {f["path"] for f in j["files"]}==set(files) and len(j["references"])==4
    print("THIRD-PARTY-P06 sizes",[(f["path"],f["bytes"]) for f in j["files"]])
def verify_google(d):
    raw=fetch("https://storage.googleapis.com/support-kms-prod/OXuob0ET7TTcHUmALoK3p14kWxbJX3nvWDWQ")
    print("THIRD-PARTY-P15 Google Play sample",len(raw),"sha256",hashlib.sha256(raw).hexdigest())
    candidates=[]
    if zipfile.is_zipfile(io.BytesIO(raw)):
        with zipfile.ZipFile(io.BytesIO(raw)) as ar:
            for info in ar.infolist():
                if info.filename.lower().endswith(".xml") and 0<info.file_size<=16*1024*1024:
                    candidates.append(ar.read(info))
    else:
        candidates.append(raw)
    for data in candidates:
        x=ET.fromstring(data)
        if not x.tag.endswith("ONIXMessage") or not x.findall("{*}Product"):continue
        for el in x.iter():
            el.tag=el.tag.split("}")[-1]
        print("THIRD-PARTY-P15 source declarations",[(p.findtext("RecordReference"),[(r.findtext("SalesRightsType"),[(c.tag,c.text) for c in r.findall("./Territory/*")]) for r in p.findall("./PublishingDetail/SalesRights")]) for p in x.findall("Product")])
        path=d/"google.xml";path.write_bytes(data)
        q=subprocess.run([sys.executable,"rights.py","audit",str(path),"--countries","US,CA,DE","--out",str(d/"google-report")],cwd=next(ROOT.glob("*--aab35e--p15")),text=True,capture_output=True)
        print("THIRD-PARTY-P15 CLI",q.returncode,q.stdout.strip(),q.stderr.strip())
        obj=json.loads((d/"google-report"/"audit.json").read_text())
        def rows(value):
            if isinstance(value,dict):
                if "record_reference" in value and "country" in value and "status" in value:
                    yield (value["record_reference"],value["country"],value["status"])
                else:
                    for val in value.values():yield from rows(val)
            elif isinstance(value,list):
                for val in value:yield from rows(val)
        results=list(rows(obj))
        assert len(results)==3*len(x.findall("Product"))
        print("THIRD-PARTY-P15 results",results)
        return
    raise ValueError("no reference message in the primary sample")
for fn in (verify_sfizz,verify_google):
    with tempfile.TemporaryDirectory() as td:fn(pathlib.Path(td))
