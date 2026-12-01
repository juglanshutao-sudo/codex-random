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
    if phase == "ready" and who == "chair":
        return {"kind": "open", "action": scene["opening"], "line": scene["call"]}
    if phase == "open":
        if who in HANDS and who not in table["marks"]:
            other = next(hand for hand in HANDS if hand != who)
            line = scene["second"] if other in table["marks"] else scene["first"]
            return {"kind": "place", "action": scene["action"], "line": line, "rest": scene["rest"]}
        if who == "chair" and set(table["marks"]) == set(HANDS):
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
