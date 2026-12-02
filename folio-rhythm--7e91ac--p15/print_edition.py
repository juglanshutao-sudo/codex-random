"""Compile one or more plates to print-ready PDFs and screen proofs."""
import argparse
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from frieze import compile_edition

def make_book(sources, output, pitch, length):
    if output.exists():
        raise ValueError("choose a new output directory")
    if len({p.stem for p in sources}) != len(sources):
        raise ValueError("motif filenames need distinct stems")
    output.parent.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as temp:
        work = Path(temp)
        bundle = work/"bundle"
        bundle.mkdir()
        env = dict(os.environ, XDG_CACHE_HOME=str(work/"cache"), XDG_CONFIG_HOME=str(work/"config"))
        pages = {"specimen":[],"register":[]}
        for source in sources:
            folder = bundle/source.stem
            compile_edition(source,folder,pitch,length)
            for kind,thumbnail in (("specimen","preview.png"),("register","register.png")):
                pdf = folder/f"{kind}.pdf"
                for target,options in ((pdf,["--export-text-to-path"]),(folder/thumbnail,["--export-width=980"])):
                    subprocess.run(["inkscape",str(folder/f"{kind}.svg"),*options,
                                    f"--export-filename={target}"],env=env,check=True,capture_output=True)
                pages[kind].append(pdf)
        for kind,name in (("specimen","orchard.pdf"),("register","orchard-register.pdf")):
            subprocess.run(["pdfunite",*map(str,pages[kind]),str(bundle/name)],check=True,capture_output=True)
        bundle.rename(output)

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("output",type=Path)
    p.add_argument("motifs",type=Path,nargs="+")
    p.add_argument("--pitch",type=float,default=22)
    p.add_argument("--length",type=float,default=135)
    a = p.parse_args()
    try:
        make_book(a.motifs,a.output,a.pitch,a.length)
    except (OSError,ValueError,SyntaxError,subprocess.SubprocessError) as e:
        p.exit(2,f"print edition: {e}\n")
    print(f"{len(a.motifs)} A4 plates in {a.output/'orchard.pdf'}")
