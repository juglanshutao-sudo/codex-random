"""Produce the terminal demonstration with a disposable house model."""
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
with TemporaryDirectory() as directory:
    house = str(Path(directory) / "house.json")
    for args in (["predict","proofreader","hyphenation"],["lookup","acrylaldehyde"],
                 ["predict","hyphenation","--explain"],["fit","Hyphenation","7"],
                 ["train","--labels","examples/house.txt","--output",house],
                 ["predict","Proofreader","Newsroom","--model",house],
                 ["correct","proof-reader","--model",house,"--output",house],
                 ["predict","Proofreader","--model",house]):
        output = subprocess.run([sys.executable,"-B",str(ROOT/"hyphen_lab.py"),*args],cwd=ROOT,
                                text=True,capture_output=True,check=True).stdout
        print("$ python hyphen_lab.py " + " ".join(args).replace(house,"house.json"))
        print(output.replace(house,"house.json"))
