"""Render the 20-second V0 with concealed scene names and PCM subtraction proof."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from foley import RATE, add, integer, make_anchors, sound, write_wav

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("out",type=Path)
    dst=parser.parse_args().out
    dst.mkdir(parents=True,exist_ok=True)
    dry=np.zeros(RATE*20,dtype="<i2")
    samples=make_anchors()
    probes=[(6,"01-braid"),(14,"04-wood")]
    for at,key in probes:
        dry[at*RATE:at*RATE+len(samples[key])]=samples[key]
    summary={"seconds":20,"rate":RATE,"anchors":[],"scenes":{}}
    for at,key in probes:
        summary["anchors"].append({"frame":at*RATE,"source":key,"sha256_pcm":hashlib.sha256(samples[key].tobytes()).hexdigest()})
    sets={"A":[(0,"surf",19.9,.32),(.8,"gull",2.5,.14),(2.9,"horn",1.7,.19),(10.2,"chain",1.75,.15),(16.7,"timber",2.7,.19)],
          "B":[(0,"room",20,.036),(.1,"chop",3.75,.27),(3.8,"burner",7.8,.12),(9.4,"pour",3.3,.26),(13.1,"fry",6.7,.19),(17.3,"spoon",2.2,.19)]}
    for label,events in sets.items():
        context=np.zeros(RATE*20)
        for i,(at,kind,dur,gain) in enumerate(events):
            add(context,at,sound(kind,dur,f"{label}/{i}"),gain)
        bed=integer(context)
        mix=bed.astype("int32")+dry
        assert abs(mix).max()<32767
        write_wav(dst/f"{label}.wav",mix)
        write_wav(dst/f"{label}-context.wav",bed)
        diff=mix-bed.astype("int32")-dry
        summary["scenes"][label]={"peak_pcm":int(abs(mix).max()),"subtraction_max_error":int(abs(diff).max())}
    write_wav(dst/"shared.wav",dry)
    (dst/"measurements.json").write_text(json.dumps(summary,indent=2)+"\n")
if __name__=="__main__":
    main()
