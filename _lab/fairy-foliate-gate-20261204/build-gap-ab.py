#!/usr/bin/env python3
"""Deterministic QA-only split-source variant from the exact archived partial EPUB."""
import hashlib, io, json, math, pathlib, subprocess, sys, tempfile, zipfile
import xml.etree.ElementTree as ET
from decimal import Decimal
from array import array
from copy import copy

BASE_SHA="3257c045d59915fafd67734667e8450ddd3d81a12faa161aa0fb6722328172dc"
ORIGINAL="EPUB/retake-audio.mp3"
SPINE1="EPUB/retake-overlay.smil"
OPF="EPUB/book.opf"
SAMPLE=16000
expected=[("heading",0,905),("retake-segment-2",905,2445),("bell2",4825,5980),
          ("fog",8120,9785),("end",11625,12675)]
omitted=[(2445,4825),(5980,8120),(9785,11625)]
def sha(b):return hashlib.sha256(b).hexdigest()
def ff(*args, input=None):
    return subprocess.run(["ffmpeg","-nostdin","-v","error", *args],input=input,
                          stdout=subprocess.PIPE,check=True).stdout
def decode(path):
    b=ff("-i",str(path),"-map","0:a:0","-ac","1","-ar",str(SAMPLE),"-c:a","pcm_s16le","-f","s16le","-")
    assert len(b)%2==0
    return b
def ms(clock):
    h,m,s=clock.split(":")
    x=(Decimal(h)*3600+Decimal(m)*60+Decimal(s))*1000
    assert x==int(x)
    return int(x)
def ncc(a,b):
    aa=array("h",a); bb=array("h",b)
    assert sys.byteorder=="little" and len(aa)==len(bb)>0
    n=len(aa); sa=sum(aa);sb=sum(bb)
    dot=sum(x*y for x,y in zip(aa,bb,strict=True))-sa*sb/n
    return dot/math.sqrt((sum(x*x for x in aa)-sa*sa/n)*(sum(x*x for x in bb)-sb*sb/n))
def patch_once(s,old,new):
    assert s.count(old)==1,old
    return s.replace(old,new)
def build(b):
    with zipfile.ZipFile(io.BytesIO(b)) as src, tempfile.TemporaryDirectory() as tmp:
        assert sha(b)==BASE_SHA and src.testzip() is None
        p=pathlib.Path(tmp)
        source=p/"original.mp3";source.write_bytes(src.read(ORIGINAL)); pcm=decode(source)
        assert len(pcm)==12780*16*2
        smil=src.read(SPINE1).decode()
        book=src.read(OPF).decode()
        pars=ET.fromstring(smil).findall(".//{*}par")
        observed=[]
        assets={}
        evidence=[]
        for i,par in enumerate(pars,1):
            text=par.find("{*}text"); audio=par.find("{*}audio")
            old=audio.attrib.copy()
            assert old["src"]=="retake-audio.mp3"
            anchor=text.attrib["src"]
            assert anchor.startswith("revised-1.xhtml#")
            a,z=ms(old["clipBegin"]),ms(old["clipEnd"])
            observed.append((anchor.split("#",1)[1],a,z))
            witness=pcm[a*32:z*32]
            name=f"qa-separate-span-{i:02d}.mp3"
            target=p/name
            ff("-f","s16le","-ar",str(SAMPLE),"-ac","1","-i","pipe:0","-map_metadata","-1",
               "-flags:a","+bitexact","-c:a","libmp3lame","-b:a","48k",str(target),input=witness)
            new=decode(target)
            corr=ncc(witness,new)
            assert corr>=.985
            audio_old=f'<audio src="retake-audio.mp3" clipBegin="{old["clipBegin"]}" clipEnd="{old["clipEnd"]}"/>'
            duration=f"{Decimal(z-a)/1000:.3f}"
            audio_new=f'<audio src="{name}" clipBegin="0s" clipEnd="{duration}s"/>'
            smil=patch_once(smil,audio_old,audio_new)
            assets["EPUB/"+name]=target.read_bytes()
            evidence.append({"anchor":anchor,"source_slice_ms":[a,z],"new_duration_ms":z-a,
                             "source_pcm_sha256":sha(witness),"decoded_variant_pcm_sha256":sha(new),
                             "encoded_sha256":sha(assets["EPUB/"+name]),"ncc":corr,
                             "decoded_samples":len(new)//2})
        assert observed==expected and sum(z-a for _,a,z in observed)==6315
        replacement="".join(f'<item id="qa-separate-span-{i:02d}" href="qa-separate-span-{i:02d}.mp3" media-type="audio/mpeg"/>'
                            for i in range(1,6))
        book=patch_once(book,'<item id="retake-audio" href="retake-audio.mp3" media-type="audio/mpeg"/>',replacement)
        assert "retake-audio.mp3" not in smil and "retake-audio.mp3" not in book
        assert ORIGINAL not in assets and b"retake-audio.mp3" not in src.read("EPUB/retake-overlay1.smil")
        dst=io.BytesIO()
        unchanged={}
        with zipfile.ZipFile(dst,"w") as out:
            for info in src.infolist():
                name=info.filename
                if name==ORIGINAL:continue
                original=src.read(name)
                if name==SPINE1: contents=smil.encode()
                elif name==OPF:contents=book.encode()
                else:contents=original;unchanged[name]=sha(original)
                out.writestr(copy(info),contents)
            for name,content in assets.items():out.writestr(zipfile.ZipInfo(name),content,zipfile.ZIP_DEFLATED)
        result=dst.getvalue()
        with zipfile.ZipFile(io.BytesIO(result)) as out:
            assert out.testzip() is None and out.infolist()[0].filename=="mimetype" and out.infolist()[0].compress_type==0
            assert ORIGINAL not in out.namelist()
            assert all(sha(out.read(n))==h for n,h in unchanged.items())
            routed=list(ET.fromstring(out.read(SPINE1)).findall(".//{*}par"))
            assert len(routed)==5
            assert [x.find("{*}text").get("src") for x in routed]==[d["anchor"] for d in evidence]
            assert [x.find("{*}audio").get("src") for x in routed]==[n.split("/")[1] for n in assets]
            assert sum(int(Decimal(x.find("{*}audio").get("clipEnd")[:-1])*1000) for x in routed)==6315
            assert all(x.find("{*}audio").get("clipBegin")=="0s" for x in routed)
            assert [n for n in out.namelist() if n.endswith(".mp3") and n not in assets]==["EPUB/retake-audio1.mp3"]
    return result,{"input_sha256":sha(b),"variant_sha256":sha(result),"format":"MP3 LAME 48kbps 16kHz mono; EPUB core media; gapless decoder length checked","full_old_source_decoded_ms":12780,"spine1_duration_ms":6315,"omitted_source_intervals_ms":omitted,"removed_entire_original_first_spine_asset":True,"unchanged_entries":unchanged,"clips":evidence,"native_reader_run":False}
    
if __name__=="__main__":
    original=pathlib.Path(sys.argv[1]).read_bytes()
    dest=pathlib.Path(sys.argv[2]);dest.mkdir(parents=True,exist_ok=True)
    new,report=build(original)
    (dest/"qa-only-separated-partial.epub").write_bytes(new)
    (dest/"original-partial.epub").write_bytes(original)
    (dest/"receipt.json").write_text(json.dumps(report,indent=2)+"\n")
