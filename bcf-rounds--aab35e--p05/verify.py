"""Run the synthetic acceptance suite. Optionally test the pinned official sample."""
import argparse
import sys
import unittest
from pathlib import Path

from bcf_rounds.diff import compare
from bcf_rounds.reader import load_package


def check_reference(path):
    topics = load_package(path)
    guid = "1b66b5cb-18b4-4edd-a700-d02c3a673710"
    comment_id = "a4ea8296-5d17-498e-8a85-5a2518ebe3c5"
    view_id = "bd634f89-bec7-4cb1-be74-2057c5fea0fb"
    if set(topics) != {guid}:
        raise ValueError("unexpected reference topic identities")
    topic = topics[guid]
    if (topic["title"], topic["status"], topic["comments"][comment_id]["viewpoint_guid"]) != (
        "Document Reference External", "Open", view_id
    ):
        raise ValueError("unexpected reference fields or comment linkage")
    if not all(topic["viewpoints"][view_id][role]["state"] == "present" for role in ("viewpoint", "snapshot")):
        raise ValueError("expected viewpoint and snapshot members")
    report = compare(topics, topics)
    if report["changes"] or report["findings"]:
        raise ValueError("unexpected changes or findings comparing the reference to itself")
    print("buildingSMART v3.0 Document Reference External: matched topic, comment, viewpoint and snapshot")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--reference", type=Path, help="buildingSMART v3.0 Document Reference External BCF")
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    tests = unittest.defaultTestLoader.discover(str(root / "tests"))
    if not unittest.TextTestRunner(verbosity=2).run(tests).wasSuccessful():
        sys.exit(1)
    if args.reference:
        check_reference(args.reference)
