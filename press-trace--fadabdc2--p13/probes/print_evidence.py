"""Optional vector PDF export for the three checked-in example packets."""
from pathlib import Path
import os
from subprocess import run
from tempfile import TemporaryDirectory

import pymupdf


def main():
    evidence = Path(__file__).resolve().parents[1]/"evidence"
    with TemporaryDirectory() as tmp:
        env = dict(os.environ, XDG_CONFIG_HOME=tmp, XDG_CACHE_HOME=tmp, INKSCAPE_PROFILE_DIR=tmp)
        for name in ("exchange","reblocked","circle"):
            merged = pymupdf.open()
            for i,f in enumerate(sorted((evidence/name).glob("plate-*.svg"))):
                pdf = Path(tmp)/f"{i}.pdf"
                run(["inkscape",str(f),"--export-type=pdf",f"--export-filename={pdf}"], env=env,check=True)
                with pymupdf.open(pdf) as doc:
                    merged.insert_pdf(doc)
            assert len(merged) == 2
            assert all("ARRIVAL MARKS" in pg.get_text() for pg in merged)
            merged.save(evidence/f"{name}.pdf",garbage=4,deflate=True)
            if name == "exchange":
                merged[0].get_pixmap(matrix=pymupdf.Matrix(1.1,1.1)).save(evidence/"preview.png")
            print(f"{name}.pdf • {len(merged)} landscape pages • {merged[0].rect}")
            merged.close()


if __name__ == "__main__":
    main()
