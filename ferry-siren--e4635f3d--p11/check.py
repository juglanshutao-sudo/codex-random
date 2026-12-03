"""Read the published PCM/score, recombine parts, and report independent chapter measures."""
import argparse
import json
import hashlib
from pathlib import Path
import xml.etree.ElementTree as ET
import numpy as np
from scipy.io import wavfile

from siren import read_score
from rehearsal import passage


def audit(score, folder):
    sr, stereo = wavfile.read(folder/"dawn.wav")
    assert stereo.dtype == np.int16 and stereo.shape == (round(score["duration"]*sr),2)
    stems, pans = [], []
    for r in score["rings"]:
        rate, mono = wavfile.read(folder/f'stem-{r["id"]}.wav')
        assert rate == sr and mono.shape == (len(stereo),)
        stems.append(mono)
        angle = (r["pan"]+1)*np.pi/4
        pans.append([np.cos(angle),np.sin(angle)])
    remix = np.rint(np.column_stack(stems).astype(float) @ np.array(pans))
    assert np.array_equal(remix, stereo)
    chapters, metrics = [], []
    for i,c in enumerate(score["chapters"]):
        rate, ch = wavfile.read(folder/f'chapter-{c["id"]}.wav')
        end = (score["chapters"]+[{"start":score["duration"]}])[i+1]["start"]
        assert sr == rate and len(ch) == round(end*sr)-round(c["start"]*sr)
        chapters.append(ch)
        x=ch.astype(float)/32768
        metrics.append(dict(id=c["id"], frames=len(ch),
                            RMS_dBFS=[round(float(v),2) for v in 10*np.log10(np.maximum((x*x).mean(axis=0),1e-16))],
                            peak_dBFS=round(float(20*np.log10(max(abs(x).max(),1e-8))),2)))
    assert np.array_equal(np.concatenate(chapters),stereo)
    plate = ET.parse(folder/"plate.svg")
    ink = "".join(plate.getroot().itertext())
    for r in score["rings"]:
        assert r["name"] in ink and f'{len(r["degrees"])} 孔' in ink
    edition = json.loads((folder/"edition.json").read_text(encoding="utf-8"))
    assert edition["format"]=="ferry-siren-1" and edition["rate"]==sr and edition["frames"]==len(stereo)
    expected = {"dawn.wav","plate.svg","score.json","study.wav","rehearsal.svg"}
    expected.update("stem-"+r["id"]+".wav" for r in score["rings"])
    expected.update("chapter-"+c["id"]+".wav" for c in score["chapters"])
    assert set(edition["files"])==expected
    for name, digest in edition["files"].items():
        assert hashlib.sha256((folder/name).read_bytes()).hexdigest()==digest
    assert read_score(folder/"score.json")==score
    rate, study = wavfile.read(folder/"study.wav")
    start, length, _, _ = passage(score)
    first, last = round(start*sr), round((start+length)*sr)
    n = last-first
    padding = round(.35*sr)
    assert rate==sr and study.shape==(4*n+3*padding,2)
    margin=round(sr*.015)
    refparts = [np.rint(v[first:last,None].astype(float)*p).astype(np.int16) for v,p in zip(stems,pans)]
    refparts.append(stereo[first:last])
    for i,ref in enumerate(refparts):
        a = i*(n+padding)
        assert np.array_equal(study[a+margin:a+n-margin],ref[margin:n-margin])
        if i<3:
            assert not study[a+n:a+n+padding].any()
    leaf = "".join(ET.parse(folder/"rehearsal.svg").getroot().itertext())
    assert all(r["name"] in leaf for r in score["rings"])
    return dict(rate=sr, frames=len(stereo), channels=2, mix_equals_stems=True,
                concatenated_chapters_equal_master=True, verified_edition_hashes=len(expected),
                study_frames=len(study), study_source_window=[start,start+length],
                study_voices_match_original_pcm=True, chapters=metrics)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("score",type=Path)
    parser.add_argument("folder",type=Path)
    args=parser.parse_args()
    print(json.dumps(audit(read_score(args.score),args.folder),indent=2))
