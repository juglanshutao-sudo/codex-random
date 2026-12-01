"""Validate pinned third-party fixtures and compare every page after a real CLI run."""
from pathlib import Path
import hashlib
import sys
import tempfile
import subprocess
from urllib.request import urlopen
import argparse
from test_embossfold import ROOT, signatures

BASE = "https://raw.githubusercontent.com/daisy/pipeline-mod-braille/4aa40ac0c1106e6b8ff03e4dbe79967c90affa2a/pef-utils/pef-utils/src/test/resources/"
RNG = "https://braillespecs.github.io/pef/validation/pef-2008-1.rng"
CASES = {
    "merged_sections.pef": ("d59a163dfdd7abe8e3d7454e6a60c4b3053a23478683f582c38517a05833ae1a",2,2,2),
    "merged_volumes.pef": ("3f4f00c489a7c1adf7e9af5880d5fc9d087430e0fa75d317e57914c6bcd0752e",2,2,2),
    "pef_4.pef": ("4404d6b5ad94a33563ea31168011f29260db01c9280b6c0f2c2b0347e075657d",3,25,50),
}
def checked(path, url, digest):
    if not path.exists():
        with urlopen(url, timeout=20) as r:
            data = r.read()
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError(f"source hash mismatch for {url}")
        path.write_bytes(data)
    assert hashlib.sha256(path.read_bytes()).hexdigest() == digest, path
    return path

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inputs", type=Path, help="local directory with the 3 pinned samples")
    parser.add_argument("--schema", type=Path, help="local copy of the pinned official schema")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as work:
        d = Path(work)
        schema = checked(args.schema or d/"schema.rng", RNG,
                         "42530b9834f5fc03968cf00ded306f6fa780b14732e9a135d8aca6b31072f6d0")
        for name, (sha,v,s,p) in CASES.items():
            source = checked((args.inputs or d)/name, BASE+name, sha)
            out = d/(name+".job")
            base = [sys.executable, str(ROOT/"embossfold.py"), "pack", "--sheets-per-volume", "10"]
            strict = subprocess.run(base+[str(source),"--schema",str(schema),"--out",str(out)],
                                    capture_output=True, text=True)
            assert strict.returncode == 2 and "datatype" in strict.stderr and not out.exists(), strict.stderr
            got = subprocess.check_output(base+[str(source),"--out",str(out)], text=True)
            assert got.strip() == f"{v} volume(s), {s} physical sheet(s), {p} source page(s)", got
            assert signatures(source)==signatures(out/"book.pef")
            # The 2009 RNG's dc:date pattern is YYYY-MM-DD. All inputs add +02:00.
            # Make an explicitly marked disposable metadata-only derivative.
            local = d/(name+".date-normalized")
            data = source.read_bytes()
            assert data.count(b"2013-08-20+02:00") == 1
            local.write_bytes(data.replace(b"2013-08-20+02:00",b"2013-08-20"))
            strict_out = d/(name+".strict-job")
            subprocess.run(base+[str(local),"--schema",str(schema),"--out",str(strict_out)],
                           capture_output=True, text=True, check=True)
            assert signatures(source)==signatures(strict_out/"book.pef")
            check = [sys.executable, str(ROOT/"embossfold.py"), "verify", "--sheets-per-volume", "10"]
            verified = subprocess.check_output(check + [str(out),str(source)], text=True).strip()
            subprocess.run(check + [str(strict_out),str(local),"--schema",str(schema)],
                           capture_output=True, text=True, check=True)
            print(f"{name}: {verified}")
            print(f"{name}: raw RNG rejected dc:date 2013-08-20+02:00; raw pack {got.strip()}; "
                  "all page rows, gaps and layouts identical; metadata-only derivative and output both RNG-valid")
if __name__ == "__main__":
    main()
