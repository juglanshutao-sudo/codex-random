"""Verify released / bundled valid catalogs using CPython and the host GNU C library."""
import ctypes
import gettext
import hashlib
import io
import json
import locale
import os
import platform
import sys
import tempfile
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from examples.make_catalog import SLOTS, build
from mo_trail import Catalog


def native_functions():
    lib = ctypes.CDLL(None)
    signatures = {
        "bindtextdomain": [ctypes.c_char_p, ctypes.c_char_p],
        "bind_textdomain_codeset": [ctypes.c_char_p, ctypes.c_char_p],
        "dgettext": [ctypes.c_char_p, ctypes.c_char_p],
        "dngettext": [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_char_p, ctypes.c_ulong],
    }
    for name, types in signatures.items():
        function = getattr(lib, name)
        function.argtypes = types
        function.restype = ctypes.c_char_p
    return lib


def check(blob, domain, directory, lib):
    catalog = Catalog(blob)
    assert not catalog.audit()["issues"]
    independent = gettext.GNUTranslations(io.BytesIO(blob))
    domain_bytes = domain.encode()
    lib.bindtextdomain(domain_bytes, os.fsencode(directory))
    lib.bind_textdomain_codeset(domain_bytes, b"UTF-8")
    calls = Counter()
    for entry in catalog.entries:
        if not entry.original:
            continue
        result = catalog.query(entry.key)
        assert result["status"] == "hit" and result["agree"] in (True, None)
        forms = result["records"][0]["forms"]
        fields = entry.original.split(b"\0")
        context, sep, plain = fields[0].decode(catalog.charset).partition("\x04")
        if not sep:
            plain = context
        else:
            calls["context_keys"] += 1
        if len(fields) == 1:
            python = independent.pgettext(context, plain) if sep else independent.gettext(plain)
            glibc = lib.dgettext(domain_bytes, entry.key).decode()
            assert forms[0] == python == glibc, (domain, entry.key)
            calls["singular_queries"] += 1
        else:
            plural = fields[1].decode(catalog.charset)
            for n in (0, 1, 2, 5):
                python = (independent.npgettext(context, plain, plural, n) if sep
                          else independent.ngettext(plain, plural, n))
                glibc = lib.dngettext(domain_bytes, entry.key, fields[1], n).decode()
                assert forms[independent.plural(n)] == python == glibc, (domain, entry.key, n)
                calls["plural_queries"] += 1
    absent = b"MO TRAIL independent absent key"
    assert catalog.query(absent)["status"] == "miss"
    assert independent.gettext(absent.decode()) == lib.dgettext(domain_bytes, absent).decode() == absent.decode()
    return {"domain": domain, "sha256": hashlib.sha256(blob).hexdigest(),
            "header": catalog.header(), "checks": dict(calls), "miss_queries": 1}


if __name__ == "__main__":
    os.environ["LANGUAGE"] = "fr"
    locale.setlocale(locale.LC_ALL, "fr_FR.UTF-8")
    functions = native_functions()
    results = []
    with tempfile.TemporaryDirectory(prefix="p07-mo-oracle-") as tmp:
        root = Path(tmp)
        lc = root / "fr" / "LC_MESSAGES"
        lc.mkdir(parents=True)
        for name, endian, slots in [("p07-little", "<", SLOTS), ("p07-big", ">", SLOTS),
                                     ("p07-hashless", ">", ())]:
            data = build(endian, slots=slots)
            (lc / (name + ".mo")).write_bytes(data)
            results.append(check(data, name, root, functions))
    installed = Path("/usr/share/locale")
    for name in ("libsecret", "gst-plugins-base-1.0", "vte-2.91", "gtk30"):
        data = (installed / "fr" / "LC_MESSAGES" / (name + ".mo")).read_bytes()
        results.append(check(data, name, installed, functions))
    print(json.dumps({"python": platform.python_version(), "libc": platform.libc_ver(),
                      "locale": locale.setlocale(locale.LC_MESSAGES), "catalogs": results}, indent=2))
