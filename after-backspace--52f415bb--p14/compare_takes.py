"""Check the exported FLACs and cut a three-part lossless listening study from them."""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
from render import encode, fade
from verify import decode

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("exports",type=Path,help="Directory containing master.flac, direct.flac and memory.flac")
    parser.add_argument("study",type=Path,help="Destination FLAC for the three listening windows")
    parser.add_argument("report",type=Path,help="Destination JSON")
    args = parser.parse_args()
    rate = 48000
    exports = {}
    tracks = {}
    for name in ("master","direct","memory"):
        path = args.exports/(name+".flac")
        tracks[name] = decode(path)
        assert tracks[name].shape == (96*rate,2)
        exports[name] = {"frames":len(tracks[name]),"bytes":path.stat().st_size,
                         "file_sha256":hashlib.sha256(path.read_bytes()).hexdigest(),
                         "decoded_f32_sha256":hashlib.sha256(tracks[name].tobytes()).hexdigest()}
    maxerr = float(abs(tracks["master"]-tracks["direct"]-tracks["memory"]).max())
    assert maxerr<4e-7
    chunks = []
    windows = []
    end = 0
    for name,start,stop in (("direct",8.66,11.08),("memory",87.20,90.55),("master",90.0,95.4)):
        excerpt = tracks[name][round(start*rate):round(stop*rate)].copy()
        for channel in excerpt.T:
            fade(channel,rate,.012,.025)
        if chunks:
            chunks.append(np.zeros((round(.55*rate),2),dtype=np.float32))
            end += .55
        windows.append({"track":name,"original":[start,stop],"study_start":round(end,3)})
        chunks.append(excerpt)
        end += len(excerpt)/rate
    encode(args.study,np.concatenate(chunks),rate)
    payload = {"rate":rate,"exports":exports,"stem_sum_peak_error":maxerr,
               "study_seconds":round(end,3),"study_windows":windows}
    args.report.write_text(json.dumps(payload,indent=2)+"\n")

if __name__=="__main__":
    main()
