"""Run isolated public rehearsals, inspect PDF contents and render a proof sheet."""
from contextlib import ExitStack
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
from rehearse import Reader, ROLES, run, score, table_at, move


def clean(text):
    return re.sub(r"\s+", "", text)


def main():
    ready_witness = []
    for nod_order in itertools.permutations(ROLES[:2]):
        table = table_at()
        with ExitStack() as stack:
            readers = {role:Reader(stack, role) for role in ROLES}
            for role in nod_order:
                curtain = readers["chair"].observe(table)
                assert curtain is None, "premature curtain"
                ready_witness.append({"arrival_order":list(nod_order), "ready":list(table["ready"]), "chair":curtain})
                assert readers[role].observe(table)["kind"] == "ready"
                move(table, role, "ready")
                assert readers[role].observe(table) is None
            curtain = readers["chair"].observe(table)
            assert curtain["kind"] == "open"
            ready_witness.append({"arrival_order":list(nod_order), "ready":list(table["ready"]), "chair":curtain["kind"]})
            move(table, "chair", "open")
            assert all(readers[role].observe(table) is None for role in ROLES[:2]), "moving before downbeat"
    orders = []
    for values in itertools.product("CPT", repeat=3):
        order = "".join(values)
        rows = run(order)
        for act in (1,2,3):
            scene = [row for row in rows if row["act"] == act]
            assert [row["kind"] for row in scene] == (["ready","ready"] if act == 1 else []) + ["open","cue","place","place","hold","seal","grip","grip","grip","release","clear","clear"]
            assert {row["role"] for row in scene if row["kind"] == "grip"} == set(ROLES)
            objects = [r for r in scene if r["kind"] == "place"]
            for index,row in enumerate(objects):
                branch = "first" if index == 0 or order[act-1] == "T" else "second"
                assert row["line"] == score(row["role"])["acts"][act-1][branch]
        orders.append(order)
    silent = run("TCP", quiet=True, pass_actions=True)
    assert all("默读" in row["line"] for row in silent if "line" in row)
    assert sum("略过" in row["action"] for row in silent if row["kind"] == "place") == 6
    disruptions = []
    for act, lost_role in itertools.product((1,2,3), ("cup", "paper", "both")):
        learners = set(ROLES[:2]) if lost_role == "both" else {lost_role}
        follow = run("TTT", miss={act: learners})
        scene = [r for r in follow if r["act"] == act]
        assert {r["role"] for r in scene if r["kind"] == "ask"} == learners
        retry = next(i for i,r in enumerate(scene) if r["kind"] == "repeat")
        for who in ROLES[:2]:
            places = [i for i,r in enumerate(scene) if r["kind"] == "place" and r["role"] == who]
            assert len(places) == 1
            if who in learners:
                assert places[0] > retry
        assert sum(r["kind"] == "open" for r in follow) == 3
        assert sum(r["kind"] == "release" for r in follow) == 3
        disruptions.append(f"{act}:{lost_role}")
    heard = [r["action"] for r in run("CCC") if r["kind"] == "hold"]
    seen = [r["action"] for r in silent if r["kind"] == "hold"]
    assert len(heard) == len(seen) == 3
    assert heard[0] != seen[0] and heard[2] != seen[2]
    assert heard[1] == seen[1]
    # A re-sent nod or duplicated place must not count an actor a second time.
    illegal = table_at()
    for role in ROLES[:2]:
        move(illegal, role, "ready")
    move(illegal, "chair", "open")
    move(illegal, "chair", "cue", missed=("paper",))
    move(illegal, "cup", "place")
    blocked = []
    for role, action in (("cup","place"),("paper","place"),("chair","hold"),("chair","repeat")):
        try:
            move(illegal, role, action)
        except ValueError:
            blocked.append(role + "/" + action)
        else:
            raise AssertionError(f"accepted premature {role}/{action}")
    move(illegal, "paper", "ask")
    move(illegal, "chair", "repeat")
    move(illegal, "paper", "place")
    move(illegal, "chair", "hold")
    proofs = []
    documents = {}
    private_sizes = {}
    front_images = []
    for role in (*ROLES,"after"):
        doc = fitz.open(ROOT / "print" / f"{role}.pdf")
        assert len(doc) == (1 if role == "after" else 2)
        if role != "after":
            assert "各向收凳人点头" in clean(doc[0].get_text())
            front_images.append(doc[0].get_pixmap().digest.hex())
            private = clean(doc[1].get_text())
            private_sizes[role] = sorted({round(span["size"],1) for block in doc[1].get_text("dict")["blocks"] if "lines" in block for line in block["lines"] for span in line["spans"]})
            assert 14.8 in private_sizes[role]
            if role == "chair":
                for act in score(role)["acts"]:
                    assert clean(act["hold"]) in private and clean(act["silent_hold"]) in private
            assert clean(score(role)["ready"]) in private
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
    assert len(set(front_images)) == 1
    for role in ("cup","chair"):
        with fitz.open(ROOT/"print"/(role + ".pdf")) as doc:
            doc[1].get_pixmap(matrix=fitz.Matrix(1.4,1.4),alpha=False).save(ROOT/"evidence"/("V3-" + role + ".png"))
    canvas=Image.new("RGB",(proofs[0].width*len(proofs)+8*(len(proofs)-1),proofs[0].height),"#b0b9b1")
    for i, image in enumerate(proofs):
        canvas.paste(image,(i*(image.width+8),0))
    canvas.save(ROOT/"evidence"/"print-proofs.jpg",quality=90)
    print(json.dumps({"separate_process_start_witnesses":ready_witness,"start_ready_permutations":2,"no_move_before_downbeat":True,"three_process_rehearsals":orders,"endings_checked":len(orders),
                      "missed_cue_scenarios":disruptions,"duplicate_and_early_moves_rejected":blocked,
                      "hold_pairs_checked":3,"private_point_sizes":private_sizes,"public_pages_identical":True,
                      "quiet_and_passed_actions":6,"role_text_isolation":3,"A4_pages":documents},
                     ensure_ascii=False,indent=2))


if __name__ == "__main__":
    main()
