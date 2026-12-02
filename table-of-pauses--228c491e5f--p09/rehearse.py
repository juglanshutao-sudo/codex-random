"""Local table rehearsal. Every actor process receives exactly one private score."""
import argparse
from contextlib import ExitStack
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
ROLES = ("cup", "paper", "chair")
NAMES = {"cup": "借杯人", "paper": "折票人", "chair": "收凳人"}
ACTS = ("报数", "注销", "留座")


def score(role):
    return json.loads((ROOT / "scores" / f"{role}.json").read_text(encoding="utf-8"))


def write_packet(pipe, data):
    pipe.write(json.dumps(data, ensure_ascii=False) + "\n")
    pipe.flush()


class Reader:
    def __init__(self, stack, role):
        self.role = role
        self.process = stack.enter_context(subprocess.Popen(
            [sys.executable, "-I", "-B", str(ROOT / "tools/reader.py")],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8",
        ))
        stack.callback(self.process.stdin.close)
        write_packet(self.process.stdin, score(role))

    def observe(self, table):
        visible = {key: value for key, value in table.items() if key != "saw_cue"}
        visible["saw_cue"] = self.role in table["saw_cue"]
        write_packet(self.process.stdin, visible)
        return json.loads(self.process.stdout.readline())


def table_at(act=1):
    return {"act": act, "phase": "ready", "ready": [], "marks": [], "grips": [], "asking": [], "saw_cue": []}


def move(table, who, kind, missed=()):
    phase = table["phase"]
    if kind == "ready" and phase == "ready" and table["act"] == 1 and who in ROLES[:2] and who not in table["ready"]:
        table["ready"].append(who)
    elif kind == "open" and phase == "ready" and who == "chair" and (table["act"] > 1 or len(table["ready"]) == 2):
        table["phase"] = "calling"
    elif kind == "cue" and phase == "calling" and who == "chair":
        table["phase"] = "open"
        table["saw_cue"] = [role for role in ROLES[:2] if role not in missed]
    elif kind == "ask" and phase == "open" and who in ROLES[:2] and who not in table["saw_cue"] and who not in table["asking"]:
        table["asking"].append(who)
    elif kind == "repeat" and phase == "open" and who == "chair" and table["asking"]:
        table["saw_cue"].extend(table["asking"])
        table["asking"].clear()
    elif kind == "place" and phase == "open" and who in table["saw_cue"] and who not in table["marks"]:
        table["marks"].append(who)
    elif kind == "hold" and phase == "open" and who == "chair" and len(table["marks"]) == 2:
        table["phase"] = "holding"
    elif kind == "seal" and phase == "holding" and who == "chair":
        table["phase"] = "joining"
    elif kind == "grip" and phase == "joining" and who in ROLES and who not in table["grips"]:
        table["grips"].append(who)
    elif kind == "release" and phase == "joining" and who == "chair" and len(table["grips"]) == 3:
        table["phase"] = "clearing"
    elif kind == "clear" and phase == "clearing" and who in table["marks"]:
        table["marks"].remove(who)
        if not table["marks"]:
            if table["act"] == 3:
                table["phase"] = "done"
            else:
                table.update(table_at(table["act"] + 1))
    else:
        raise ValueError(f"illegal stage transition {phase}/{who}/{kind}")


def run(order, quiet=False, pass_actions=False, miss=None):
    table = table_at()
    rows = []
    miss = miss or {}
    table["quiet"] = quiet
    with ExitStack() as stack:
        readers = {role: Reader(stack, role) for role in ROLES}
        while table["phase"] != "done":
            offers = {role: reader.observe(table) for role, reader in readers.items()}
            available = [role for role, event in offers.items() if event is not None]
            if not available:
                raise RuntimeError(f"deadlock at {table}")
            both = available == ["cup", "paper"] and all(offers[r]["kind"] == "place" for r in available)
            # If an actor already sees the signal, they may finish first while the other
            # asks for a repeat. This reproduces the late viewer seeing an occupied mark.
            if both:
                cue = order[table["act"] - 1]
                actors = {"C": ["cup"], "P": ["paper"], "T": ["cup", "paper"]}[cue]
            else:
                actors = available[:1]
            for who in actors:
                event = dict(offers[who])
                event.update({"role": who, "act": table["act"], "beat": len(rows) + 1})
                if pass_actions and event["kind"] == "place":
                    event["action"] = "略过物件动作，只把自己的记号送入内区。"
                    event.pop("rest")
                if quiet and "line" in event:
                    event["line"] = "（默读，场内无台词）"
                event["together"] = both and len(actors) == 2
                rows.append(event)
                move(table, who, event["kind"], miss.get(table["act"], ()))
    return rows


def read_role(role):
    card = score(role)
    common = score("public")
    print(f"空椅　{card['name']} / {card['surname']}\n{common['premise']}\n")
    print(f"{common['equipment']}\n{common['setup']}\n")
    for label, text in common["rules"]:
        print(label, text)
    print(common["access"])
    print(f"\n只有你知道　{card['memory']}\n{card['charge']}")
    print(card["ready"])
    headings = {"opening": "开幕", "call": "说", "action": "动", "first": "尚未", "second": "已经", "rest": "余拍", "seal": "合幕句", "hold": "等一拍", "silent_hold": "无声替奏"}
    for act in card["acts"]:
        print("\n" + act["title"])
        for key in ("opening","call","hold","silent_hold","action","first","second","rest","seal"):
            value = act.get(key)
            if value and key in headings:
                print(headings[key], value)


def cue_order(value):
    value = value.upper()
    if len(value) != 3 or any(letter not in "CPT" for letter in value):
        raise argparse.ArgumentTypeError("order requires three letters from C, P, T")
    return value


def cue_loss(value):
    result = {}
    for item in value.split(","):
        act, colon, role = item.partition(":")
        if not colon or act not in ("1", "2", "3") or role not in ("cup", "paper", "both"):
            raise argparse.ArgumentTypeError("use e.g. 1:paper,2:both")
        roles = ROLES[:2] if role == "both" else (role,)
        result.setdefault(int(act), set()).update(roles)
    return result


def transcript(rows):
    printed_act = None
    for row in rows:
        act = row["act"]
        if act != printed_act:
            print(f"\n第{act}幕　{ACTS[act - 1]}")
            printed_act = act
        prefix = "〈同期〉" if row["together"] else ""
        print(f"{row['beat']:02}　{NAMES[row['role']]}　{prefix}{row['action']}")
        if "line" in row:
            print("　　" + row["line"])
        if "rest" in row:
            print("　　" + row["rest"])
    print("\n三次松手。第四把椅子留在原处。")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--role", choices=ROLES, help="read only this actor's printable content")
    parser.add_argument("--order", type=cue_order, default="CPT", help="one letter per act: Cup/Paper/Together")
    parser.add_argument("--quiet", action="store_true", help="read all dialogue silently")
    parser.add_argument("--pass-actions", action="store_true", help="replace both object actions with visible counters")
    parser.add_argument("--miss", type=cue_loss, help="miss an opening nod, e.g. 1:paper,2:both")
    parser.add_argument("--json", action="store_true", help="emit machine-readable public trace")
    args = parser.parse_args()
    if args.role:
        read_role(args.role)
        return
    rows = run(args.order, args.quiet, args.pass_actions, args.miss)
    if args.json:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
    else:
        print("数字样演｜三个独立读谱进程｜公开回放（含本次说出的台词）")
        transcript(rows)


if __name__ == "__main__":
    main()
