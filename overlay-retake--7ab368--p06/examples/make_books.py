"""Rebuild the miniature books. Requires ffmpeg compiled with libflite."""
from decimal import Decimal
import subprocess
import sys
import tempfile
from pathlib import Path
from lxml import etree as E

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from book import CT, EP, O, S, X, clock_string, pack, serial

OLD=[
("Pier",[
("h1","title","Pier notes"),("p","signal","Watch the blue flag."),("p","scale","The mark is 1.5 metres high."),
("p","bell","A bell rings."),("p","repeat-a","Listen again."),("p","repeat-b","Listen again."),
("p","fog","Fog covers the steps."),("p","turn","Turn east. Walk slowly."),("p","end","Close the gate.")]),
("Cabin",[("h1","title","Cabin notes"),("p","signal","Dim the lamp."),("p","done","Rest here.")])]
NEW=[
("Pier",[
("h1","heading","Pier notes"),("p",None,"Watch the blue flag."),("p","scale","The mark is 15 metres high."),
("p","bell2","A bell rings."),("p","repeat-b","Listen again."),("p","repeat-a","Listen again."),
("p","fog","Fog covers the steps."),("p","turn1","Turn east."),("p","turn2","Walk slowly."),("p","end","Close the gate.")]),
("Cabin",[("h1","heading","Cabin notes"),("p","signal","Dim the lamp."),("p","new","Fold the map."),("p","done","Rest here.")])]


def run_ffmpeg(args,stdin=None):
    return subprocess.run(["ffmpeg","-threads","1","-hide_banner","-loglevel","error",*args],
        input=stdin,check=True,stdout=subprocess.PIPE).stdout


def make(narrated):
    rows = OLD if narrated else NEW
    ns = O[1:-1]
    dc="{http://purl.org/dc/elements/1.1/}"
    root=E.Element(O+"package",nsmap={None:ns,"dc":dc[1:-1]},version="3.0",attrib={"unique-identifier":"pub"})
    md=E.SubElement(root,O+"metadata")
    E.SubElement(md,dc+"title").text="Harbour field notes"
    E.SubElement(md,dc+"identifier",id="pub").text="urn:harbour:"+("original" if narrated else "revised")
    E.SubElement(md,dc+"language").text="en"
    E.SubElement(md,O+"meta",property="dcterms:modified").text="2026-12-02T00:00:00Z"
    man=E.SubElement(root,O+"manifest")
    spine=E.SubElement(root,O+"spine")
    cont=E.Element(CT+"container",nsmap={None:CT[1:-1]},version="1.0")
    E.SubElement(E.SubElement(cont,CT+"rootfiles"),CT+"rootfile",{"full-path":"EPUB/book.opf","media-type":"application/oebps-package+xml"})
    files={"mimetype":b"application/epub+zip","META-INF/container.xml":serial(cont)}
    def add(key,href,mime,**attr):
        return E.SubElement(man,O+"item",{"id":key,"href":href,"media-type":mime,**attr})
    def xhtml(title):
        doc=E.Element(X+"html",nsmap={None:X[1:-1],"epub":EP[1:-1]},lang="en")
        head=E.SubElement(doc,X+"head")
        E.SubElement(head,X+"title").text=title
        return doc,E.SubElement(doc,X+"body")
    nav,body=xhtml("Contents")
    toc=E.SubElement(body,X+"nav",{EP+"type":"toc"})
    E.SubElement(toc,X+"h1").text="Contents"
    ol=E.SubElement(toc,X+"ol")
    add("nav","toc.xhtml","application/xhtml+xml",properties="nav")
    total=Decimal(0)
    for n,(title,segments) in enumerate(rows,1):
        filename=("old-" if narrated else "revised-")+str(n)+".xhtml"
        doc,body=xhtml(title)
        E.SubElement(E.SubElement(ol,X+"li"),X+"a",href=filename).text=title
        item=add("c"+str(n),filename,"application/xhtml+xml")
        E.SubElement(spine,O+"itemref",idref="c"+str(n))
        smil=E.Element(S+"smil",nsmap={None:S[1:-1],"epub":EP[1:-1]},version="3.0")
        seq=E.SubElement(E.SubElement(smil,S+"body"),S+"seq",{EP+"textref":filename})
        samples=bytearray()
        for kind,anchor,line in segments:
            el=E.SubElement(body,X+kind)
            if anchor:
                el.set("id",anchor)
            el.text=line
            if narrated:
                with tempfile.TemporaryDirectory() as temp:
                    script=Path(temp)/"utterance.txt"
                    script.write_text(line)
                    pcm=run_ffmpeg(["-f","lavfi","-i",f"flite=textfile={script}:voice=slt","-ar","16000","-ac","1","-f","s16le","-"])
                begin=Decimal(len(samples))/32000
                samples.extend(pcm)
                end=Decimal(len(samples))/32000
                par=E.SubElement(seq,S+"par")
                E.SubElement(par,S+"text",src=filename+"#"+anchor)
                E.SubElement(par,S+"audio",src=f"track{n}.mp3",clipBegin=clock_string(begin),clipEnd=clock_string(end))
        files["EPUB/"+filename]=serial(doc)
        if narrated:
            oid=f"sync{n}"
            item.set("media-overlay",oid)
            add(oid,oid+".smil","application/smil+xml")
            files["EPUB/"+oid+".smil"]=serial(smil)
            add(f"audio{n}",f"track{n}.mp3","audio/mpeg")
            files[f"EPUB/track{n}.mp3"]=run_ffmpeg(["-f","s16le","-ar","16000","-ac","1","-i","-","-codec:a","libmp3lame","-b:a","32k","-f","mp3","-"],samples)
            E.SubElement(md,O+"meta",property="media:duration",refines="#"+oid).text=clock_string(end)
            total+=end
    if narrated:
        E.SubElement(md,O+"meta",property="media:duration").text=clock_string(total)
    files["EPUB/toc.xhtml"]=serial(nav)
    files["EPUB/book.opf"]=serial(root)
    pack(files,HERE/("narrated.epub" if narrated else "revised.epub"))


if __name__=="__main__":
    make(True)
    make(False)

