"""Render the selected manuscript locally with Pandoc's CSL implementation."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET

STYLES = Path(__file__).resolve().parent / "styles"
NS = "{http://purl.org/net/xbiblio/csl}"


class Manuscript:
    def __init__(self, items, order, profile):
        self.pandoc = shutil.which("pandoc")
        if not self.pandoc:
            raise ValueError("Pandoc with --citeproc is required. Install Pandoc, or use --engine local for an unverified offline estimate.")
        if profile not in ("editor", "suffix"):
            raise ValueError("unknown citation style")
        self.style = (STYLES / f"{profile}.csl").read_bytes()
        self.profile = profile
        self.version = self.run(["--version"]).splitlines()[0]
        ranks = {key: i for i, key in enumerate(order, 1)}
        self.keys = list(items)
        self.records = []
        paragraphs = []
        for i, (k, item) in enumerate(items.items()):
            # Only declared source fields enter the experiment. Local synthetic
            # IDs avoid Markdown parsing of arbitrary user IDs, including spaces.
            ref = f"lensref{i}"
            self.records.append(dict(id=ref, type="book", title=item.title,
                                     author=[n.source() for n in item.names],
                                     issued={"date-parts": [[item.year]]},
                                     **{"call-number": f"lens{ranks[k]:09d}"}))
            paragraphs.append(f"[@{ref}]")
        self.markdown = "---\nsuppress-bibliography: true\n---\n\n" + "\n\n".join(paragraphs)

    def run(self, args, manuscript=None):
        result = subprocess.run([self.pandoc, *args], input=manuscript, encoding="utf-8",
                                capture_output=True)
        if result.returncode or result.stderr.strip():
            detail = result.stderr.strip() or f"exit {result.returncode}"
            raise ValueError(f"Pandoc citeproc: {detail}")
        return result.stdout

    def render(self, stage):
        # Each counterfactual changes only the three disambiguation options.
        # Final runs use exactly the bytes of the published style.
        style = self.style
        if stage != "final":
            document = ET.fromstring(style)
            citation = document.find(NS + "citation")
            citation.set("disambiguate-add-names", str(self.profile == "editor" and stage != "initial").lower())
            citation.set("disambiguate-add-givenname", str(self.profile == "editor" and stage == "given").lower())
            citation.set("disambiguate-add-year-suffix", "false")
            style = ET.tostring(document, encoding="utf-8")
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            csl, refs = folder / "selected.csl", folder / "selected.json"
            csl.write_bytes(style)
            refs.write_text(json.dumps(self.records, ensure_ascii=False), encoding="utf-8")
            text = self.run(["--citeproc", "--csl", str(csl), "--bibliography", str(refs),
                             "-f", "markdown", "-t", "plain", "--wrap=none"], self.markdown)
        paragraphs = text.strip().split("\n\n")
        if len(paragraphs) != len(self.keys):
            raise ValueError("Pandoc returned an unexpected number of citation paragraphs")
        return dict(zip(self.keys, paragraphs))

    def provenance(self, trace):
        return dict(engine="Pandoc citeproc", version=self.version, trace=trace,
                    style_sha256=hashlib.sha256(self.style).hexdigest())
