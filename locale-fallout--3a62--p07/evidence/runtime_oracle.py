"""Cross-check post-compilation availability on all bundled release snapshots."""
import gettext
import hashlib
import json
import os
from pathlib import Path
import subprocess
import shutil
import sys
import tempfile
from collections import Counter

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
from fallout import load, status

tool = os.getenv("MSGFMT", "msgfmt")
totals = {}
with tempfile.TemporaryDirectory() as tmp:
    for release in ("old", "new", "hello/2.10", "hello/2.12.1"):
        path = Path(tmp, "snapshots", release)
        shutil.copytree(root / "demo" / release, path)
        inputs = [*path.rglob("*.po"), *path.rglob("*.pot")]
        initial = {p: hashlib.sha256(p.read_bytes()).digest() for p in inputs}
        for p in inputs:
            p.chmod(0o444)
        counts = Counter()
        for domain in load(path).values():
            for po in domain.locales.values():
                binary = Path(tmp, "oracle.mo")
                subprocess.run([tool, "-o", binary, path / po.file], check=True)
                with binary.open("rb") as fp:
                    mo = gettext.GNUTranslations(fp)
                for entry in domain.template.entries.values():
                    for slot in range(po.rule[0]) if entry.msgid_plural else [None]:
                        source = entry.msgid if entry.msgctxt is None else entry.msgctxt + "\x04" + entry.msgid
                        lookup = source if slot is None else (source, slot)
                        raw = mo._catalog.get(lookup)
                        measured = "fallback" if raw is None else "blank_output" if raw == "" else "translated"
                        predicted = status(entry, po, slot)
                        expected = predicted if predicted in ("blank_output", "translated") else "fallback"
                        assert expected == measured, (release, po.file, lookup, expected, measured)
                        counts[measured] += 1
        assert all(hashlib.sha256(p.read_bytes()).digest() == digest for p, digest in initial.items())
        totals[release] = dict(sorted(counts.items()))
print(json.dumps(totals, indent=2))
