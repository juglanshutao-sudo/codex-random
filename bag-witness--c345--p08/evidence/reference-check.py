"""Use an installed Library of Congress bagit-python to create or verify the folio."""
import argparse
from pathlib import Path
import bagit

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("operation", choices=("create", "verify"))
parser.add_argument("bag", type=Path)
args = parser.parse_args()
if args.operation == "create":
    bag = bagit.make_bag(str(args.bag), checksums=["sha256", "sha512"], bag_info={
        "Bagging-Date": "2026-12-01", "Bag-Software-Agent": "bagit-python commit 4bd2713c",
        "External-Identifier": "Library of Congress Flickr Commons 2478433644"})
else:
    bag = bagit.Bag(str(args.bag))
print("bagit-python", bagit.VERSION, "validate:", bag.validate())
