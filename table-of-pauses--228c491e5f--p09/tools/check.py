"""Run isolated public rehearsals, inspect PDF contents and render a proof sheet."""
import itertools
import json
from pathlib import Path
import re
import subprocess
import sys

import fitz
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from rehearse import ROLES, run, score


def clean(text):
    return re.sub(r"\s+", "", text)


def main():
    orders = []
    for values in itertools.product("CPT", repeat=3):
        order = "".join(values)
        rows = run(order)
        for act in (1,2,3):
            scene = [row for row in rows if row["act"] == act]
            assert [row["kind"] for row in scene] == ["open","place","place","seal","grip","grip","grip","release","clear","clear"]
            assert {row["role"] for row in scene if row["kind"] == "grip"} == set(ROLES)
            for row in scene[1:3]:
                branch = "first" if row is scene[1] or order[act-1] == "T" else "second"
                assert row["line"] == score(row["role"])["acts"][act-1][branch]
        orders.append(order)
    silent = run("TCP", quiet=True, pass_actions=True)
    assert all("默读" in row["line"] for row in silent if "line" in row)
    assert sum("略过" in row["action"] for row in silent) == 6
    proofs = []
    documents = {}
    for role in (*ROLES,"after"):
        doc = fitz.open(ROOT / "print" / f"{role}.pdf")
        assert len(doc) == (1 if role == "after" else 2)
        if role != "after":
            private = clean(doc[1].get_text())
            assert score(role)["surname"] in private
            for other in ROLES:
                for scene in score(other)["acts"]:
                    for key in ("first","second","call","seal"):
                        if key in scene:
                            assert (clean(scene[key]) in private) == (other == role)
            display = clean(subprocess.check_output([sys.executable,"-B",str(ROOT/"rehearse.py"),"--role",role],text=True))
            assert all((score(other)["memory"] in display) == (role==other) for other in ROLES)
        documents[role] = len(doc)
        for i, page in enumerate(doc):
            assert abs(page.rect.width-595.28)<.1 and abs(page.rect.height-841.89)<.1
            if i==0 and role in ("paper","chair"):
                continue
            pix = page.get_pixmap(matrix=fitz.Matrix(.85,.85),alpha=False)
            proofs.append(Image.frombytes("RGB",(pix.width,pix.height),pix.samples))
    canvas=Image.new("RGB",(proofs[0].width*len(proofs)+8*(len(proofs)-1),proofs[0].height),"#b0b9b1")
    for i, image in enumerate(proofs):
        canvas.paste(image,(i*(image.width+8),0))
    canvas.save(ROOT/"evidence"/"print-proofs.jpg",quality=90)
    print(json.dumps({"three_process_rehearsals":orders,"endings_checked":len(orders),
                      "quiet_and_passed_actions":6,"role_text_isolation":3,"A4_pages":documents},
                     ensure_ascii=False,indent=2))


if __name__ == "__main__":
    main()
