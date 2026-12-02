"""Three original short scores and material presets, authored in world coordinates."""
from __future__ import annotations
import copy
from .score import SCHEMA, validate

PALETTES = {
 "paper":{"background":"#f3ebdc","ink":"#213b4b","muted":"#7c7b71","floor":"#d8c7a9","backdrop":"#e4d7c1","accent":"#c4563b","far":"#57717b","near":"#254957","torso":"#d46b48","skin":"#dfbd87","pin":"#d2a148","shadow":"#c1ae8f"},
 "shadow":{"background":"#ead8b0","ink":"#252d2d","muted":"#6d674f","floor":"#b99563","backdrop":"#d3af74","accent":"#b24f32","far":"#5b5850","near":"#292f31","torso":"#373b37","skin":"#4d4a41","pin":"#b88c48","shadow":"#b89a6c"},
 "blueprint":{"background":"#e4eef0","ink":"#183d55","muted":"#577581","floor":"#c3d8de","backdrop":"#d3e3e8","accent":"#c56543","far":"#7a9eaf","near":"#275c77","torso":"#4b8195","skin":"#d8d5bf","pin":"#d19d45","shadow":"#b8cbd1"}}


def keys(points, curve="smooth"):
    return [{"time":t,"value":v,"curve":curve} for t,v in points]


def _base():
    chains = {
      "left_arm":{"anchor":[-.27,.72],"lengths":[.55,.50],"rest":[-155,90],"limits":[[-240,90],[5,155]],"width":.145,"tip":"hand","depth":-2,"color":"far"},
      "right_arm":{"anchor":[.27,.72],"lengths":[.55,.50],"rest":[-25,-90],"limits":[[-110,210],[-155,-5]],"width":.145,"tip":"hand","depth":2,"color":"near"},
      "left_leg":{"anchor":[-.17,0],"lengths":[.82,.83],"rest":[-120,55],"limits":[[-180,-20],[2,150]],"width":.18,"tip":"foot","depth":-1,"color":"far"},
      "right_leg":{"anchor":[.17,0],"lengths":[.82,.83],"rest":[-60,-55],"limits":[[-160,0],[-150,-2]],"width":.18,"tip":"foot","depth":1,"color":"near"}}
    duration = 5.0
    targets = {"left_arm":[-.68,1.67],"right_arm":[.68,1.67],"left_leg":[-.38,.08],"right_leg":[.38,.08]}
    return {"schema":SCHEMA,"title":"Pinjoint paper theatre","author":"Original score / P14","duration":duration,"fps":24,
      "contact_priority":"pins-first","rig":{"name":"The Courier","silhouette":"paper","head_radius":.205,"torso_height":.82,"chains":chains},
      "tracks":{"root":keys([(0,[0,1.57]),(duration,[0,1.57])]),"rotation":keys([(0,0),(duration,0)]),
                "targets":{name:keys([(0,p),(duration,p)]) for name,p in targets.items()}},
      "contacts":[{"chain":"left_leg","start":0,"end":duration,"point":[-.38,.08],"label":"left planted"},
                  {"chain":"right_leg","start":0,"end":duration,"point":[.38,.08],"label":"right planted"}],
      "cues":[{"time":0,"label":"Settle"}],
      "stage":{"width":1000,"height":720,"bounds":[-2.7,-.45,2.7,3.7],"palette":"paper","backdrop":"arch","grain":.35,"show_title":True,
               "subtitle":"A score for paper, pins and small gestures","props":[]}}


def make_template(name="wave"):
    s = _base()
    if name == "wave":
        s["title"] = "01 / A greeting through the window"
        s["tracks"]["targets"]["right_arm"] = keys([(0,[.68,1.67]),(1.1,[1.12,2.66]),(1.8,[.92,2.91]),(2.4,[1.15,2.66]),(3.0,[.92,2.91]),(3.6,[1.15,2.70]),(5,[.68,1.67])])
        s["tracks"]["targets"]["left_arm"] = keys([(0,[-.68,1.67]),(1.2,[-.45,1.82]),(3.8,[-.45,1.82]),(5,[-.68,1.67])])
        s["tracks"]["root"] = keys([(0,[0,1.57]),(1.4,[-.05,1.55]),(3.6,[-.05,1.55]),(5,[0,1.57])])
        s["cues"] = [{"time":0,"label":"Arrive"},{"time":1.1,"label":"Raise"},{"time":1.8,"label":"Two small waves"},{"time":3.6,"label":"Return"}]
    elif name == "bow":
        s["title"] = "02 / An offering at dusk"
        s["stage"].update({"palette":"shadow","backdrop":"sun","subtitle":"An offering, a bow, a held breath"})
        s["tracks"]["root"] = keys([(0,[0,1.57]),(1.4,[.06,1.50]),(2.8,[.10,1.36]),(3.6,[.10,1.36]),(5,[0,1.57])])
        s["tracks"]["rotation"] = keys([(0,0),(1.4,-5),(2.8,-22),(3.6,-22),(5,0)])
        s["tracks"]["targets"]["left_arm"] = keys([(0,[-.68,1.67]),(1.4,[-.25,1.93]),(2.8,[.24,1.85]),(3.6,[.24,1.85]),(5,[-.68,1.67])])
        s["tracks"]["targets"]["right_arm"] = keys([(0,[.68,1.67]),(1.4,[.82,2.08]),(2.8,[1.03,1.93]),(3.6,[1.03,1.93]),(5,[.68,1.67])])
        s["stage"]["props"] = [{"shape":"diamond","position":[0,.13],"size":.15,"attach":"right_arm","color":"accent"}]
        s["cues"] = [{"time":0,"label":"Gather"},{"time":1.4,"label":"Offer"},{"time":2.8,"label":"Bow"},{"time":3.6,"label":"Rise"}]
    elif name == "step":
        s["title"] = "03 / Across the paper bridge"
        s["duration"] = 6.0
        s["stage"].update({"palette":"blueprint","backdrop":"plain","subtitle":"Release, travel, land — one foot at a time"})
        s["tracks"]["root"] = keys([(0,[-.6,1.57]),(.6,[-.6,1.52]),(2.1,[-.15,1.54]),(2.7,[-.15,1.57]),(4.3,[.45,1.54]),(5,[.45,1.57]),(6,[.45,1.57])])
        s["tracks"]["rotation"] = keys([(0,0),(1.4,-5),(2.7,0),(3.7,5),(5,0),(6,0)])
        s["tracks"]["targets"]["left_leg"] = keys([(0,[-.98,.08]),(.8,[-.98,.08]),(1.4,[-.65,.38]),(2.1,[-.20,.08]),(6,[-.20,.08])])
        s["tracks"]["targets"]["right_leg"] = keys([(0,[-.22,.08]),(2.7,[-.22,.08]),(3.4,[.30,.40]),(4.3,[.92,.08]),(6,[.92,.08])])
        s["tracks"]["targets"]["left_arm"] = keys([(0,[-1.28,1.67]),(1.5,[-1.12,2.11]),(2.7,[-.83,1.67]),(3.8,[-.30,2.0]),(5,[-.23,1.67]),(6,[-.23,1.67])])
        s["tracks"]["targets"]["right_arm"] = keys([(0,[.08,1.67]),(1.5,[.56,2.10]),(2.7,[.53,1.67]),(3.8,[1.10,2.16]),(5,[1.13,1.67]),(6,[1.13,1.67])])
        s["contacts"] = [
            {"chain":"left_leg","start":0,"end":.8,"point":[-.98,.08],"label":"left support"},
            {"chain":"right_leg","start":0,"end":2.7,"point":[-.22,.08],"label":"right support"},
            {"chain":"left_leg","start":2.1,"end":6,"point":[-.20,.08],"label":"left landing"},
            {"chain":"right_leg","start":4.3,"end":6,"point":[.92,.08],"label":"right landing"}]
        s["cues"] = [{"time":0,"label":"Stand"},{"time":.8,"label":"Left release"},{"time":2.1,"label":"Left landing"},{"time":2.7,"label":"Right release"},{"time":4.3,"label":"Right landing"},{"time":5,"label":"Still"}]
    else:
        from .score import ScoreError
        raise ScoreError("template: choose wave, bow or step")
    return validate(copy.deepcopy(s))
