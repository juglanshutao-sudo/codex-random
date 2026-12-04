"""Use only the private Foliate process's accessibility UI. Fail closed on ambiguous widgets."""
import json, pathlib, subprocess, sys, time
from datetime import datetime, timezone

import pyatspi as a

pid = int(sys.argv[1])
win = int(sys.argv[2])
out = pathlib.Path(sys.argv[3]).resolve()

def x(*args):
    return subprocess.check_output(["xdotool", *map(str, args)], text=True).strip()

def focus():
    assert int(x("getwindowfocus")) == win, "native Foliate focus lost"

def walk(items, depth=0):
    if depth > 18:
        return
    for item in items:
        if item is None:
            continue
        try:
            states = item.getState()
            visible = states.contains(a.STATE_SHOWING) and states.contains(a.STATE_VISIBLE)
            if visible:
                yield item
            yield from walk(item, depth + 1)
        except Exception:
            continue

def candidates():
    for app in a.Registry.getDesktop(0):
        if app is None or app.get_process_id() != pid:
            continue
        for n in walk([app]):
            try:
                ex = n.queryComponent().getExtents(a.DESKTOP_COORDS)
                if ex.width <= 0 or ex.height <= 0:
                    continue
                yield n, {"name": n.name or "", "description": n.description or "",
                          "role": n.getRoleName(), "extents": [ex.x, ex.y, ex.width, ex.height]}
            except Exception:
                continue

def snap(name):
    rows = list(candidates())
    (out / (name+".json")).write_text(json.dumps([r for _,r in rows],ensure_ascii=False,indent=2))
    return rows

def wait_label(name, roles, key):
    for _ in range(15):
        rows = snap(key)
        matches = [(n,r) for n,r in rows if r["role"] in roles and name in (r["name"],r["description"])]
        if len(matches)==1:
            return matches[0]
        if len(matches)>1:
            raise RuntimeError(f"ambiguous {name}: {len(matches)}")
        time.sleep(.33)
    raise RuntimeError(f"no visible accessibility control: {name}")

def stamp(label, info=None):
    with (out/"controls.utc.tsv").open("a") as f:
        f.write(datetime.now(timezone.utc).isoformat()+"\t"+label+"\t"+json.dumps(info or {})+"\n")

def activate(node, row):
    # GTK exposes a logical toggle and a wrapper with the same name and 0,0 extents.
    # Use the native AT-SPI action of the uniquely named control; never coordinate-guess.
    focus()
    assert node.get_process_id()==pid, row
    acts=node.queryAction()
    found=[(i,acts.getName(i).lower()) for i in range(acts.nActions)
           if acts.getName(i).lower() in {"click","toggle","activate","press"}]
    assert len(found)==1, (row,found)
    assert acts.doAction(found[0][0]), (row,found)


def take():
    focus()
    x("mousemove","--window",win,600,730)
    roles={"push button","toggle button","menu","menu item","push button menu","menu button"}
    node,r=wait_label("Narration",{"toggle button"},"a11y-footer")
    stamp("activate-Narration-toggle",r)
    activate(node,r)
    # Author's MediaOverlayBox has 0.75, 1.25 preset buttons; native TTS has a speed slider
    # and pitch instead. Both presets and absence of pitch are prerequisites before clicking.
    pad={"toggle button","radio button","push button"}
    wait_label("0.75",pad,"a11y-narration")
    wait_label("1.25",pad,"a11y-narration")
    assert not any("Pitch" in (r["name"],r["description"]) for _,r in snap("a11y-mo")), "TTS UI present"
    node,r=wait_label("Play/Pause",roles,"a11y-play")
    stamp("activate-Media-overlay-Play/Pause",r)
    activate(node,r)
    time.sleep(15)
    snap("a11y-after")
    stamp("capture-control-done")

if __name__=="__main__":
    try:
        take()
    except Exception as e:
        stamp("BLOCKED-native-accessibility",{"error":str(e)})
        raise
