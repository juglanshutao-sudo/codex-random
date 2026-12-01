"""Check unit regressions and independently regenerate both weight files and paired outcomes."""
import argparse
import json
from hashlib import sha256
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent


def cli(*args, output=None):
    subprocess.run([sys.executable, "phoneme.py", *map(str,args)], cwd=ROOT, check=True, stdout=output)


def match(actual, expected):
    if actual.read_bytes() != (ROOT/expected).read_bytes():
        raise SystemExit(f"mismatch: {expected}")
    print("matches", expected, flush=True)


def verify_corrections(tmp):
    original = "models/segment.json"
    corpus = tmp/"reviewed.tsv"
    reviewed = tmp/"reviewed.json"
    # Recreate the author's two example choices, including the exact observed candidates.
    for word, options, note in [
        ("shred", ["--candidate","3"], "Selected SH onset for shred."),
        ("phoneme", ["--phones","F OW N IY M"], "Entered the unstressed transcription for this example.")
    ]:
        decision = tmp/(word+".json")
        cli("correct",original,word,decision,*options,"--note",note,output=subprocess.DEVNULL)
        match(decision, f"examples/{word}.json")
    cli("apply", original,"data/train.tsv",corpus,tmp/"shred.json",tmp/"phoneme.json",
        "--heldout","data/heldout.tsv",output=subprocess.DEVNULL)
    cli("train",corpus,reviewed,"--skip-unalignable",output=subprocess.DEVNULL)
    receipt = json.loads((ROOT/"evidence/correction_receipt.json").read_text())
    for label, file in [("corpus",corpus),("model",reviewed)]:
        if sha256(file.read_bytes()).hexdigest() != receipt[label+"_sha256"]:
            raise SystemExit(f"mismatch: corrected {label} digest")
    for row in receipt["targets"]:
        for k, model in [("before",original),("after",reviewed)]:
            out = tmp/"alignment.json"
            with out.open("wb") as f:
                cli("align",model,row["word"],*row["target"],output=f)
            if json.loads(out.read_text()) != row[k]:
                raise SystemExit(f"mismatch: {row['word']} {k} edited-target score")
    print("matches evidence/correction_receipt.json",flush=True)
    for filename, command in [
            ("reviewed_summary.json", ["evaluate",reviewed,"data/heldout.tsv"]),
            ("reviewed_predictions.json", ["predict",reviewed,"shred","phoneme","--json"])]:
        file = tmp/filename
        with file.open("wb") as f:
            cli(*command,output=f)
        match(file, "evidence/"+filename)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--full", action="store_true", help="retrain both models and rescore all 300 words")
    args = parser.parse_args()
    subprocess.run([sys.executable, "-m", "unittest", "-v", "test_g2p", "test_review"], cwd=ROOT, check=True)
    with TemporaryDirectory(prefix="phoneme-post-") as temp:
        tmp = Path(temp)
        with (tmp/'demo.txt').open('wb') as out:
            cli("predict", "models/segment.json", "shell", "shred", "phoneme", "bookwork", "žito", output=out)
        match(tmp/'demo.txt', 'evidence/demo.txt')
        if args.full:
            for label, size in [('single',1),('segment',2)]:
                path = tmp/f'{label}.json'
                cli("train", "data/train.tsv", path, "--max-graph", size,
                    "--skip-unalignable", output=subprocess.DEVNULL)
                match(path, f'models/{label}.json')
            with (tmp/'summary.json').open('wb') as out:
                cli("evaluate", tmp/'segment.json','data/heldout.tsv','--single',tmp/'single.json',
                    '--pairs',tmp/'paired.jsonl',output=out)
            for file in ('summary.json','paired.jsonl'):
                match(tmp/file, f'evidence/{file}')
            with (tmp/"length.json").open("wb") as f:
                subprocess.run([sys.executable,"length_check.py",tmp/"paired.jsonl"],cwd=ROOT,check=True,stdout=f)
            match(tmp/"length.json","evidence/length_check.json")
            verify_corrections(tmp)


if __name__ == "__main__":
    main()
