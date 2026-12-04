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
    # The 3.1.1 GTK build flattens the verified native popover into the
    # Narration toggle's accessible name. First confirm exact semantic controls.
    for _ in range(15):
        rows=snap("a11y-narration")
        views=[r for _,r in rows if r["role"]=="toggle button" and r["description"]=="Narration"
               and all(x in r["name"] for x in ("0.75","1.25","Play/Pause","Stop")) and "Pitch" not in r["name"]]
        if len(views)==1: break
        time.sleep(.25)
    assert len(views)==1 and not any("Pitch" in r["name"] for _,r in rows),views
    focus()
    # Independently match the exact popover's visible blue circular play control,
    # observed in the prior sandboxed native capture, not a blind click.
    x0,y0,w,h=1077,619,64,64
    pixels=subprocess.check_output(["ffmpeg","-v","error","-f","x11grab","-video_size",f"{w}x{h}",
        "-i",f"{__import__('os').environ['DISPLAY']}.0+{x0},{y0}","-frames:v","1","-pix_fmt","rgb24","-f","rawvideo","-"],timeout=5)
    assert len(pixels)==w*h*3
    colors=[tuple(pixels[i:i+3]) for i in range(0,len(pixels),3)]
    blue=[(i%w,i//w) for i,(r,g,b) in enumerate(colors) if r<95 and 85<g<170 and b>180 and b-g>55]
    assert 850<=len(blue)<=1800,len(blue)
    l,t=min(x for x,y in blue), min(y for x,y in blue)
    rr,bb=max(x for x,y in blue), max(y for x,y in blue)
    assert 37<=rr-l<=50 and 37<=bb-t<=50 and 24<=(l+rr)//2<=40 and 24<=(t+bb)//2<=40, (l,t,rr,bb)
    cx,cy=(l+rr)//2,(t+bb)//2
    white=sum(min(colors[y*w+x])>235 for y in range(cy-7,cy+8) for x in range(cx-7,cx+8))
    assert white>=20,white
    stamp("click-verified-native-Media-overlay-Play",{"toggle":views[0],"play":[x0+cx,y0+cy],"blue":len(blue),"white":white})
    x("mousemove","--sync",x0+cx,y0+cy)
    focus()
    x("click",1)
    time.sleep(15)
    snap("a11y-after")
    stamp("capture-control-done")

if __name__=="__main__":
    try:
        take()
    except Exception as e:
        stamp("BLOCKED-native-accessibility",{"error":str(e)})
        raise
