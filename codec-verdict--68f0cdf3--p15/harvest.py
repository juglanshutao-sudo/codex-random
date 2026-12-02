"""Reproduce the bundled excerpts from Debian's installed GNU gettext catalogs."""
import gettext
import hashlib
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LANGS = ("fr", "ru", "ja", "zh_CN")
SOURCES = [
    ("gtk30", "libgtk-3-common", "train", 240),
    ("inkscape", "inkscape", "train", 240),
    ("glib20", "libglib2.0-data", "dev", 40),
    ("gnupg2", "gnupg-l10n", "test", 60),
]


def main():
    used_keys = set()
    used_text = set()
    rows, files = [], []
    for domain, package, split, limit in SOURCES:
        version = subprocess.check_output(["dpkg-query", "-W", "-f=${Version}", package], text=True)
        source_keys = set()
        for lang in LANGS:
            path = Path("/usr/share/locale") / lang / "LC_MESSAGES" / (domain + ".mo")
            with path.open("rb") as handle:
                catalog = gettext.GNUTranslations(handle)
            files.append(dict(domain=domain, lang=lang, package=package, version=version,
                              sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                              project=catalog.info().get("project-id-version", "")))
            options = [(key, val) for key, val in catalog._catalog.items()
                       if isinstance(key, str) and key and key not in used_keys
                       and 12 <= len(val) <= 200 and not val.isascii()
                       and all(c.isprintable() or c == "\u00a0" for c in val)]
            options.sort(key=lambda item: hashlib.sha256(item[0].encode()).digest())
            kept = 0
            for key, val in options:
                if val in used_text:
                    continue
                rows.append(dict(source=domain, split=split, lang=lang, original=key, text=val))
                used_text.add(val)
                source_keys.add(key)
                kept += 1
                if kept == limit:
                    break
        used_keys.update(source_keys)
    dest = ROOT / "corpus"
    (dest / "messages.jsonl").write_text("".join(json.dumps(row, ensure_ascii=False) + "\n"
                                                  for row in rows), encoding="utf-8")
    (dest / "manifest.json").write_text(json.dumps(files, ensure_ascii=False, indent=2) + "\n",
                                        encoding="utf-8")
    print("messages", len(rows))


if __name__ == "__main__":
    main()
