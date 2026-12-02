"""Compare an immutable OpenPeppol public blob without bundling or saving its XML."""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import sys
from urllib.request import Request, urlopen
from invoice import audit


BLOB = "bc5930214d267c9eea932d81dc479a83c1cf5021"
DIGEST = "1b7cc3ff1834c8963f2c93f30f171b58002cbf0b2c52dc8765e7e83aebb9f7c9"
URL = "https://api.github.com/repos/OpenPEPPOL/peppol-bis-invoice-3/git/blobs/" + BLOB


def verify(data):
    digest = hashlib.sha256(data).hexdigest()
    if digest != DIGEST:
        raise ValueError(f"expected SHA-256 {DIGEST}, received {digest}")
    report = audit(data)
    altered = data.replace(b">400</", b">399.99</")
    changes = [c for c in audit(altered)["checks"] if not c["pass"]]
    rules = [(c["rule"], c["delta"]) for c in changes]
    payable = report["checks"][-1]["expected"]
    if report["status"] != "pass" or payable != "1656.25" or rules != [("PEPPOL-EN16931-R120", "0.07")]:
        raise ValueError("public or modified sample did not produce the expected arithmetic")
    return {"source": URL, "sha256": digest, "bytes": len(data),
            "checks": len(report["checks"]), "declared_payable": payable,
            "public_status": report["status"], "modified_price": "399.99",
            "modified_mismatches": rules}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--download", action="store_true", help="read the published Git blob via GitHub's API")
    mode.add_argument("--file", type=Path, help="verify an already obtained copy, offline")
    args = parser.parse_args()
    try:
        if args.download:
            req = Request(URL, headers={"Accept": "application/vnd.github+json", "User-Agent": "Invoice-Rails"})
            with urlopen(req, timeout=20) as response:
                data = base64.b64decode(json.load(response)["content"])
        else:
            data = args.file.read_bytes()
        print(json.dumps(verify(data), indent=2))
    except (OSError, ValueError, KeyError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
