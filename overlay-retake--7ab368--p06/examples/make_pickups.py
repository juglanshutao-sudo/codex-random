"""Generate the four changed readings, plus two explicit editor choices for repeated cues."""
import hashlib
import json
from decimal import Decimal
from pathlib import Path
import tempfile

from make_books import run_ffmpeg

HERE = Path(__file__).resolve().parent
def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    authoring = HERE/"editor"
    authoring.mkdir(exist_ok=True)
    decisions = []
    for anchor in ("repeat-a", "repeat-b"):
        decisions.append(dict(target="EPUB/revised-1.xhtml#"+anchor,action="REUSE",
                              source="EPUB/old-1.xhtml#"+anchor,note="样书编辑按脚本旧定位选定此提示的版本。"))
    pcm = bytearray()
    for chapter,anchor,line in [(1,"scale","The mark is fifteen metres high."),(1,"turn1","Turn east."),
                                  (1,"turn2","Walk slowly."),(2,"new","Fold the map.")]:
        with tempfile.TemporaryDirectory() as folder:
            text = Path(folder)/"prompt.txt"
            text.write_text(line)
            audio = run_ffmpeg(["-f","lavfi","-i",f"flite=textfile={text}:voice=slt",
                                "-ac","1","-ar","16000","-f","s16le","-"])
        begin = Decimal(len(pcm))/32000
        pcm.extend(audio)
        end = Decimal(len(pcm))/32000
        decisions.append(dict(target=f"EPUB/revised-{chapter}.xhtml#{anchor}",action="RECORDED",
                              file="pickups.mp3",begin=str(begin)+"s",end=str(end)+"s",
                              note="样书新读段；时间按合成 PCM 样本计数。"))
    path = authoring/"pickups.mp3"
    path.write_bytes(run_ffmpeg(["-f","s16le","-ar","16000","-ac","1","-i","-",
                                 "-codec:a","libmp3lame","-b:a","32k","-f","mp3","-"],pcm))
    for row in decisions:
        if row["action"]=="RECORDED":
            row["sha256"] = digest(path)
    spec = dict(old_sha256=digest(HERE/"narrated.epub"), new_sha256=digest(HERE/"revised.epub"), decisions=decisions)
    (authoring/"decisions.json").write_text(json.dumps(spec, ensure_ascii=False, indent=2)+"\n")

if __name__ == "__main__":
    main()
