"""Export the two-page press proof and a preview with Inkscape and Poppler."""
import argparse
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory


def render(folder,budget=False):
    folder=folder.resolve()
    with TemporaryDirectory() as temporary:
        tmp=Path(temporary)
        env={**os.environ,"XDG_CACHE_HOME":str(tmp/"cache"),"INKSCAPE_PROFILE_DIR":str(tmp/"profile")}
        names=("budget",) if budget else ("plate","practice")
        for name in names:
            subprocess.run(["inkscape",str(folder/f"{name}.svg"),"--export-text-to-path",
                            "--export-filename",str(tmp/f"{name}.pdf")],env=env,check=True)
        if budget:
            pdf=folder/"budget.pdf"
            pdf.write_bytes((tmp/"budget.pdf").read_bytes())
            subprocess.run(["pdftoppm","-singlefile","-r","100","-png",str(pdf),str(folder/"budget")],check=True)
            return
        subprocess.run(["pdfunite",str(tmp/"plate.pdf"),str(tmp/"practice.pdf"),str(tmp/"edition.pdf")],check=True)
        (folder/"edition.pdf").write_bytes((tmp/"edition.pdf").read_bytes())
        subprocess.run(["pdftoppm","-r","100","-png",str(folder/"edition.pdf"),str(folder/"preview")],check=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("edition_folder",type=Path)
    parser.add_argument("--budget",action="store_true",help="render a single contact budget card")
    args=parser.parse_args()
    render(args.edition_folder,args.budget)
