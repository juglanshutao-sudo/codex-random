"""Independent, small brute-force leave-one-out oracle through the public JSON CLI."""
import argparse
import json
import random
import statistics
import subprocess
import sys
from decimal import Decimal
from pathlib import Path
from xml.etree import ElementTree as ET

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--cli", type=Path, default=Path(__file__).resolve().parents[1] / "forkleg.py")
args = parser.parse_args()
ns = "http://www.orienteering.org/datastandard/3.0"
total = mismatches = baseline_misses = baseline_extra = ties = 0
threshold = 5
for seed in [13, 71, 113]:
    randomizer = random.Random(seed)
    for size in [2, 3, 4, 9, 32]:
        root = ET.Element("ResultList", xmlns=ns, iofVersion="3.0")
        event = ET.SubElement(root,"Event")
        ET.SubElement(event,"Name").text = "Independent split trial"
        group = ET.SubElement(root,"ClassResult")
        ET.SubElement(ET.SubElement(group,"Class"),"Name").text = "Trial"
        runners = []
        for i in range(size):
            # Small support deliberately exercises ties and even/odd sample medians.
            legs = [Decimal(randomizer.choice([50, 50, 55, 60, 67, 80])) / 2 for _ in range(5)]
            runners.append(legs)
            person = ET.SubElement(group,"PersonResult")
            name = ET.SubElement(ET.SubElement(person,"Person"),"Name")
            ET.SubElement(name,"Family").text = "Trial"
            ET.SubElement(name,"Given").text = str(i)
            row = ET.SubElement(person,"Result")
            ET.SubElement(row,"BibNumber").text = str(i)
            ET.SubElement(row,"Time").text = str(sum(legs))
            ET.SubElement(row,"Status").text = "OK"
            elapsed = 0
            for code, duration in zip(["31","31","47","31"],legs):
                elapsed += duration
                split = ET.SubElement(row,"SplitTime")
                ET.SubElement(split,"ControlCode").text = code
                ET.SubElement(split,"Time").text = str(elapsed)
        proc = subprocess.run([sys.executable,"-B",str(args.cli),"-","-f","json"],
                              input=ET.tostring(root),capture_output=True,check=True)
        rows = json.loads(proc.stdout, parse_float=Decimal)
        count = 0
        for row in rows:
            runner, leg = int(row["bib"]), row["leg"] - 1
            others = [legs[leg] for i, legs in enumerate(runners) if i != runner]
            own = runners[runner][leg]
            expected = statistics.median(others)
            correct = (row["peer_n"],row["peer_median_s"],row["peer_delta_s"]) == (
                size-1,expected,own-expected)
            mismatches += not correct
            total += 1
            count += 1
            ties += own in others
            # Same cohort, same seconds threshold; isolate self-inclusion only.
            should_flag = (own-expected >= threshold)
            baseline = own - statistics.median(others+[own]) >= threshold
            baseline_misses += should_flag and not baseline
            baseline_extra += baseline and not should_flag
        print(f"seed={seed} runners={size} verified_rows={count}")
print(f"rows={total} tied_rows={ties} oracle_mismatches={mismatches} "
      f"self_included_false_negatives={baseline_misses} self_included_false_positives={baseline_extra}")
assert mismatches == 0
