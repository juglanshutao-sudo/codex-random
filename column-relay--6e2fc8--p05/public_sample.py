"""Independent collation for the ENMAP 1814-04-02 French newspaper sample."""
import argparse
import hashlib
import json
from pathlib import Path
from urllib.request import urlopen
import xml.etree.ElementTree as ET

EDITION = "18140402_1"
REVISION = "8ce905238e49d7b079d46cd770f97732e9434061"
BASE = f"https://raw.githubusercontent.com/altomator/EN-data_mining/{REVISION}/Scripts/Perl/DOCS/{EDITION}/"
FILES = {
    f"{EDITION}-METS.xml": "7a4bb4e8a9fd7141e4b7e4e3155b0af6352fd6587922ab7ffdf6b044da0c8861",
    f"ALTO/{EDITION}-0001.xml": "4d0336003a76c61656f416571d788a3ee14fea613aadf069b0be8a9c3cf43e9c",
    f"ALTO/{EDITION}-0002.xml": "4e60b6e25e80623659d06ff2af8e973c41ca0e858d98bb1aa194993c03ce86f9",
}
BLOCKS = ["P1_TB00005","P1_TB00006","P1_TB00007","P2_TB00001","P2_TB00002"]


def collate(folder, fetch=False):
    for name, digest in FILES.items():
        path = folder / name
        if fetch and not path.exists():
            with urlopen(BASE + name, timeout=30) as source:
                raw = source.read()
            if hashlib.sha256(raw).hexdigest() != digest:
                raise ValueError("Unexpected download digest for " + name)
            path.parent.mkdir(exist_ok=True, parents=True)
            path.write_bytes(raw)
        if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError("Sample file differs from pinned version: " + name)
    root = ET.parse(folder / f"{EDITION}-METS.xml")
    article = root.find('.//{*}div[@ID="DIVL10"]')
    refs = article.findall(".//{*}area")
    if [a.get("BEGIN") for a in refs] != BLOCKS:
        raise ValueError("Logical article references changed")
    result = []
    for ref in refs:
        fid = ref.get("FILEID")
        href = root.find(f'.//{{*}}file[@ID="{fid}"]/{{*}}FLocat').get("{http://www.w3.org/1999/xlink}href")
        alto = ET.parse(folder / href.removeprefix("file://./"))
        block = alto.find(f'.//TextBlock[@ID="{ref.get("BEGIN")}"]')
        words = [w.get("CONTENT") for w in block.findall(".//String")]
        result.append(dict(file_id=fid, region=block.get("ID"), lines=len(block.findall("TextLine")),
                           tokens=len(words), bbox=[int(block.get(k)) for k in ("HPOS","VPOS","WIDTH","HEIGHT")]))
    return {"edition": EDITION, "revision": REVISION, "article": "DIVL10", "regions": result}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--fetch", action="store_true", help="download three pinned public XML files if absent")
    args = parser.parse_args()
    print(json.dumps(collate(args.folder, args.fetch), indent=2))
