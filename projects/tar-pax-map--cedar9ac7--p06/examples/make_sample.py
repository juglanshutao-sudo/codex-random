"""Build a synthetic archive with traceable scope changes and duplicate paths."""
import argparse
import io
import tarfile

p = argparse.ArgumentParser(description=__doc__)
p.add_argument("output")
a = p.parse_args()
with tarfile.open(a.output, "x", format=tarfile.PAX_FORMAT,
                  pax_headers={"comment": "conservation intake"}) as archive:
    for title, value, note in [
        ("specimens/" + "coastal-" * 16 + "lichen.txt", b"folio 7\n", "revised"),
        ("register.txt", b"old record\n", None),
        ("register.txt", b"new record\n", None),
    ]:
        info = tarfile.TarInfo(title)
        info.size = len(value)
        if note:
            info.pax_headers = {"comment": note}
        archive.addfile(info, io.BytesIO(value))
