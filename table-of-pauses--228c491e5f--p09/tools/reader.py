"""One score per process. Input is one private card, then visible table states."""
import json
import sys

PLAYERS = ("cup", "paper", "chair")
HANDS = ("cup", "paper")


def offer(card, table):
    who = card["id"]
    act = table["act"]
    if act not in (1, 2, 3):
        return None
    scene = card["acts"][act - 1]
    phase = table["phase"]
    if phase == "ready" and act == 1 and who in HANDS and who not in table["ready"]:
        return {"kind": "ready", "action": card["ready"]}
    if phase == "ready" and who == "chair" and (act > 1 or set(table["ready"]) == set(HANDS)):
        return {"kind": "open", "action": scene["opening"], "line": scene["call"]}
    if phase == "calling" and who == "chair":
        return {"kind": "cue", "action": "开场句结束，点头放行。举指保持。"}
    if phase == "open":
        if who in HANDS and not table["saw_cue"] and who not in table["asking"]:
            return {"kind": "ask", "action": "仍举着幕号，我没看见点头。指一下收凳人。"}
        if who == "chair" and table["asking"]:
            return {"kind": "repeat", "action": "保持原幕，再点头一次。已经送过的记号留在原处。"}
        if who in HANDS and table["saw_cue"] and who not in table["marks"]:
            other = next(hand for hand in HANDS if hand != who)
            line = scene["second"] if other in table["marks"] else scene["first"]
            return {"kind": "place", "action": scene["action"], "line": line, "rest": scene["rest"]}
        if who == "chair" and set(table["marks"]) == set(HANDS):
            cue = scene["silent_hold"] if table["quiet"] else scene["hold"]
            return {"kind": "hold", "action": cue}
    if phase == "holding" and who == "chair":
        return {"kind": "seal", "action": scene["action"], "line": scene["seal"]}
    if phase == "joining":
        if who not in table["grips"]:
            return {"kind": "grip", "action": "捏住自己面前的桌沿，保持。"}
        if who == "chair" and set(table["grips"]) == set(PLAYERS):
            return {"kind": "release", "action": "握拳举起。三人一起松手。"}
    if phase == "clearing" and who in table["marks"]:
        return {"kind": "clear", "action": "取回自己的记号。"}
    return None


def main():
    card = json.loads(sys.stdin.readline())
    for packet in sys.stdin:
        print(json.dumps(offer(card, json.loads(packet)), ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
