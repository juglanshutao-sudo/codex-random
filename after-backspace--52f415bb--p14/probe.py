"""V0 probe. Run before synthesis: mechanically reconstruct one overwritten word."""
from score import compose, page
import json
events = compose(lines=((1, "LIT<<<OUT", "copy", 1),), actions=((0, "load", 1),))
stops = [e.after for e in events if e.action != "load"]
assert stops == [1,2,3,2,1,0,1,2,3]
assert page(events)[1] == {"top": "OUT", "overstrikes": {0:"LO",1:"IU",2:"TT"}}
print(json.dumps({"stops": stops, "ink": page(events)}, ensure_ascii=False, indent=2))
