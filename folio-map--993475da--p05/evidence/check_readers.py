"""Independent Linux check with Poppler's glib library and pdftoppm."""
import ctypes as c
from ctypes.util import find_library
from hashlib import sha256
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

BASE = Path(__file__).resolve().parents[1] / "examples"
BEFORE = BASE / "north-inlet.pdf"
AFTER = BASE / "north-inlet-labelled.pdf"
EXPECTED = ["Cover", "i", "ii", "1", "2", "3", "Plate", "Plate", "App-Z", "App-AA", "App-BB", "1"]

def api(library, name, result, *arguments):
    fn = getattr(library, name)
    fn.restype = result
    fn.argtypes = arguments
    return fn

def labels(path):
    p = c.c_void_p
    glib = c.CDLL(find_library("glib-2.0"))
    gobject = c.CDLL(find_library("gobject-2.0"))
    pop = c.CDLL(find_library("poppler-glib"))
    release = api(gobject, "g_object_unref", None, p)
    free = api(glib, "g_free", None, p)
    open_doc = api(pop, "poppler_document_new_from_file", p, c.c_char_p, c.c_char_p, p)
    pages = api(pop, "poppler_document_get_n_pages", c.c_int, p)
    page = api(pop, "poppler_document_get_page", p, p, c.c_int)
    label = api(pop, "poppler_page_get_label", p, p)
    doc = open_doc(path.as_uri().encode(), None, None)
    if not doc:
        raise RuntimeError("Poppler could not open the fixture")
    result = []
    for i in range(pages(doc)):
        sheet = page(doc, i)
        raw = label(sheet)
        result.append(c.string_at(raw).decode())
        free(raw)
        release(sheet)
    release(doc)
    return result

if __name__ == "__main__":
    actual = labels(AFTER)
    assert actual == EXPECTED, actual
    print("Poppler labels:", actual)
    with TemporaryDirectory() as temp:
        hashes = []
        for i, path in enumerate([BEFORE, AFTER]):
            prefix = Path(temp) / str(i)
            subprocess.run(["pdftoppm", "-r", "72", str(path), str(prefix)], check=True)
            hashes.append([sha256(f.read_bytes()).hexdigest() for f in sorted(Path(temp).glob(f"{i}-*.ppm"))])
        assert len(hashes[0]) == 12 and hashes[0] == hashes[1]
        print("Poppler 72dpi PPM page pairs identical:", len(hashes[0]))
        print("SHA256 of joined page hashes:", sha256("".join(hashes[0]).encode()).hexdigest())
