"""Optional one-time fetch of the official IOF 3.0 example. Offline use thereafter."""
from hashlib import sha256
from pathlib import Path
from urllib.request import urlopen
import argparse

URL="https://raw.githubusercontent.com/international-orienteering-federation/datastandard-v3/24eb108e4c6b5e2904e5f8f0e49142e45e2c5230/examples/CourseData_Relay_Step4.xml"
EXPECTED="0fe2d5f571438983e6110f32abe6a8f7d85156df57dd0dd644a3e7e486acf49d"
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("output",type=Path)
    path=p.parse_args().output
    with urlopen(URL,timeout=30) as response: raw=response.read(100_000)
    if sha256(raw).hexdigest()!=EXPECTED: raise SystemExit("SHA-256 mismatch")
    with path.open("xb") as f: f.write(raw)
    print(EXPECTED,path)
