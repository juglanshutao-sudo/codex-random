"""Verify a finished export by replaying its moves through the current house rules."""
import json
from game import Match

MAX_BYTES = 8 * 1024 * 1024


def verify_record(data):
    if not isinstance(data, dict) or data.get("finished") is not True:
        raise ValueError("Choose a completed Ghost Deposition match record.")
    if data.get("mode") not in ("duo", "solo"):
        raise ValueError("The record has an unknown game mode.")
    rounds = data.get("rounds")
    if not isinstance(rounds, list) or not 1 <= len(rounds) <= 9:
        raise ValueError("The record must contain one to nine rounds.")
    replay = Match(data["mode"])
    for number, recorded in enumerate(rounds, 1):
        try:
            if number > 1:
                replay.play("next")
            for move in recorded["moves"]:
                prefix = move["prefix"]
                if not isinstance(prefix, str) or len(prefix) != len(replay.prefix) + 1:
                    raise ValueError("A fragment skips or repeats a letter.")
                replay.play("letter", prefix[-1], move["proof"])
                if replay.current["moves"][-1] != move:
                    raise ValueError("The player, fragment or sealed witness differs.")
            if recorded["result"]["reason"] in ("proof", "unsupported"):
                replay.play("challenge")
            if replay.current != recorded:
                raise ValueError("The recorded verdict, starter or penalty differs.")
        except (KeyError, IndexError, TypeError, ValueError) as err:
            raise ValueError(f"Round {number} cannot be verified: {err}") from err
    canonical = replay.view()
    if not replay.finished or json.dumps(canonical, sort_keys=True) != json.dumps(data, sort_keys=True):
        raise ValueError("The match header or final score disagrees with the replay.")
    return canonical
