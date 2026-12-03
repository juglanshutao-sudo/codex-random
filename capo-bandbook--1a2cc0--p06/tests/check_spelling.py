"""End-to-end spelling policies and independent negative controls on the part audit."""
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def call(program, *args, success=True):
    response = subprocess.run([sys.executable,"-B",str(ROOT/program),*map(str,args)],capture_output=True,text=True)
    assert response.returncode == (0 if success else 2), (args,response.stderr)
    return response


with tempfile.TemporaryDirectory() as tmp:
    base = Path(tmp)
    original = base/"source.cho"
    original.write_text("{title: Color tones}\n{key: C}\n{capo: 2}\n{soc: Echo}\n"
                        "[Db/F]one [F#/A#]two [G7(b9)/B]three [*breathe]\n{eoc}\n")
    expected = {
        "key": ("[Db/F]", "[F#/A#]"),
        "sharps": ("[C#/F]", "[F#/A#]"),
        "flats": ("[Db/F]", "[Gb/Bb]"),
    }
    for preference, (first,second) in expected.items():
        dest = base/preference
        proc = call("bandbook.py",original,dest,"--key","C","--capo",3,"--spelling",preference)
        concert = (dest/"concert.cho").read_text()
        guitar = (dest/"guitar.cho").read_text()
        assert f"{first}one {second}two [G7(b9)/B]three [*breathe]" in concert
        assert "Matched 3 chord roots and 3 slash basses" in proc.stdout
        for role in ("concert","guitar"):
            again = base/(preference+"-"+role)
            call("bandbook.py",dest/(role+".cho"),again,"--capo",3,"--spelling",preference)
            for part in ("guitar","concert"):
                # Letter-degree spelling can reconstruct an enharmonic variant when the source's
                # original chart used mixed spellings. Same preference/keys here preserve both.
                assert (again/(part+".cho")).read_text() == (dest/(part+".cho")).read_text()
        print(preference, first, second, "[G7(b9)/B] ; both file round-trips agree")
    proc = call("bandbook.py",original,base/"alias","--key","Eb","--capo",2,"--spelling","sharps")
    assert "{key: D#}" in (base/"alias/concert.cho").read_text()
    assert "{key: C#}" in (base/"alias/guitar.cho").read_text()
    print("explicit sharp spelling: concert D#, guitar C#, capo 2")

    concert_path = base/"key/concert.cho"
    part = base/"key/guitar.cho"
    guitar = part.read_text()
    changed = base/"edited.cho"
    changes = [
        ("[Bb/D]", "[B/D]", "root differs"),
        ("[Bb/D]", "[Bb/E]", "bass differs"),
        ("[E7(b9)/G#]", "[Em7(b9)/G#]", "quality differs"),
        ("[Bb/D]one", "o[Bb/D]ne", "chord anchors"),
        ("[*breathe]", "[*hold]", "annotation differs"),
        ("{soc: Echo}", "{soc: Outro}", "section"),
    ]
    for old,new,expect in changes:
        assert old in guitar, (old,guitar)
        changed.write_text(guitar.replace(old,new))
        proc = call("check_pair.py",concert_path,changed,success=False)
        assert expect in proc.stderr, proc.stderr
        print(proc.stderr.strip())
    changed.write_text(guitar.replace("[Bb/D]","[A#/D]"))
    print("Enharmonic edit accepted:",call("check_pair.py",concert_path,changed).stdout.strip())
