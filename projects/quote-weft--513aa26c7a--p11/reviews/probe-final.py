"""Compare three-slot rank enumeration to a six-permutation independent answer key."""
import itertools,json,subprocess,sys,tempfile
from pathlib import Path

def cli(*args):
    return subprocess.run([sys.executable,"-B","quote_weft.py",*map(str,args)],text=True,capture_output=True)
with tempfile.TemporaryDirectory() as temp:
    d=Path(temp); src=d/"draft"; out=d/"choice"
    words=["BAY","BEND","BIRD"]
    draft={"format":"weft-draft/1","title":"Shelf labels","quote":"Bay, bend, bird.",
        "signature":"BBB","bank":dict(zip(words,["A sheltered inlet.","A turn on a river.","A feathered animal."])),"locks":{}}
    src.write_text(json.dumps(draft))
    listing=json.loads(cli("solve",src,"--show",12).stdout)
    assert listing["count"]==6
    assert set(itertools.permutations(words))=={tuple(c["answers"]) for c in listing["candidates"]}
    candidate=listing["candidates"][4]
    made=cli("make",src,out,"--choose",candidate["selection"])
    assert made.returncode==0 and json.loads((out/"edition.json").read_text())["answers"]==candidate["answers"]
    assert cli("export",out/"edition.json",d/"reopened").returncode==0
    print("fresh six-way exact ranks",len(listing["candidates"]),"selected fifth",candidate["answers"],candidate["changes_from_first"].keys())
    print("reopened bytes identical",all(p.read_bytes()==(d/"reopened"/p.name).read_bytes() for p in out.iterdir()))
    draft["bank"]["BAY"]+=" Often sheltered.";src.write_text(json.dumps(draft))
    stale=cli("make",src,d/"stale","--choose",candidate["selection"])
    print("stale choice",stale.returncode,stale.stderr.strip(),"created",(d/"stale").exists())
    assert stale.returncode==2 and not (d/"stale").exists()
    assert cli("make",src,d/"budget","--choose",candidate["selection"],"--budget",1).returncode==3
