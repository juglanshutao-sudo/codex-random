"""Offline validation. Run from any directory. Browser-operation script is separate."""
import json, pathlib, subprocess, sys, wave
HERE=pathlib.Path(__file__).resolve().parent
def run(*args):
    return subprocess.check_output(args,cwd=HERE,text=True)
def main():
    assert json.loads(run(sys.executable,"proof/v0/probe.py"))==json.loads((HERE/"proof/v0/raw.json").read_text())
    check=json.loads(run("node","tools/check.js"))
    assert check==json.loads((HERE/"proof/v1/transport.json").read_text())
    for film,frames in [("ferry",472),("mail",485),("glass",501)]:
        with wave.open(str(HERE/"assets"/(film+".wav")),'rb') as w:
            assert (w.getnchannels(),w.getsampwidth(),w.getframerate(),w.getnframes())==(1,2,12000,frames*500)
        for reel in range(3):
            raw=(HERE/"assets"/f"{film}-{reel}.jpg").read_bytes()
            assert raw[:2]==b'\xff\xd8' and raw[-2:]==b'\xff\xd9'
    raw=json.loads(run("node","tools/trace.js","examples/ferry-perfect.json"))
    expected=[(r,p) for r,n in enumerate([196,184,92]) for p in range(n)]
    assert [(row["reel"],row["pos"]) for row in raw["rows"]]==expected
    late=json.loads(run("node","tools/trace.js","examples/ferry-late.json"))
    assert [(r["pos"],r["valid"]) for r in late["rows"][196:203]]==[(n,False) for n in range(196,202)]+[(6,True)]
    with wave.open(str(HERE/"examples/clean-join.wav"),"rb") as a, wave.open(str(HERE/"examples/late-join.wav"),"rb") as b:
        clean=a.readframes(a.getnframes()); late_audio=b.readframes(b.getnframes())
    begin,end=(196-169)*1000,(202-169)*1000
    assert len(clean)==len(late_audio)==54000
    assert clean[:begin]==late_audio[:begin] and clean[end:]==late_audio[end:]
    assert any(clean[begin:end]) and not any(late_audio[begin:end])
    print("V0: 4 manual trajectories. V1: 3 programmes, perfect and failed; two joins verified frame by frame.")
    print("7/30/60 Hz: identical %d rows. Late throw: 6 blank, 6 missing, 6 dialogue frames lost. 9 plates and 3 PCM tracks verified." % check['comparedRows'])
if __name__=="__main__": main()
