"""Check unit regressions and independently regenerate both weight files and paired outcomes."""
import argparse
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--full", action="store_true", help="retrain both models and rescore all 300 words")
    args = parser.parse_args()
    subprocess.run([sys.executable, "-m", "unittest", "-v", "test_g2p"], cwd=ROOT, check=True)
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


if __name__ == "__main__":
    main()
