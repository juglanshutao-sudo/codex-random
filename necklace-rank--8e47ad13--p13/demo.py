"""Replay the published sample workflow through the command-line interface."""
import json
from pathlib import Path
import subprocess
import sys

CLI = Path(__file__).with_name("necklace.py")


def call(*args):
    return json.loads(subprocess.check_output([sys.executable, str(CLI), *args]))


def demo():
    word = "BOOKKEEPER"
    rank = call("rank", word, word)["rank"]
    span = call("prefix", word, "BOOK")
    return {
        "codewars_fixture": {
            "bag": word, "published_one_based": 10743, "zero_based": rank,
            "recovered": call("unrank", word, rank)["sequence"],
            "total": call("count", word)["total"], "prefix_BOOK": span,
            "prefix_first": call("unrank", word, span["start"])["sequence"],
            "prefix_last": call("unrank", word, str(int(span["stop"]) - 1))["sequence"],
        },
        "euler_24": call("unrank", "0123456789", "999999"),
        "multitoken": call("--tokens", "rank", '["amber","sea glass","amber"]',
                           '["amber","sea glass","amber"]'),
    }


if __name__ == "__main__":
    print(json.dumps(demo(), indent=2, ensure_ascii=False))
