"""Create the bundled POSIX ustar example using only the Python standard library."""
import io
import sys
import tarfile

def make(path):
    with tarfile.open(path, "w", format=tarfile.USTAR_FORMAT) as archive:
        for kind, name, value in [
            ("directory", "edition", None), ("file", "edition/master", b"first\n"),
            ("link", "edition/proof", "edition/master"), ("file", "edition/master", b"second\n"),
            ("link", "edition/review", "edition/proof"), ("file", "cover", b"front\n")
        ]:
            member = tarfile.TarInfo(name)
            if kind == "directory":
                member.type, member.mode = tarfile.DIRTYPE, 0o755
            elif kind == "link":
                member.type, member.linkname = tarfile.LNKTYPE, value
            else:
                member.size = len(value)
            archive.addfile(member, io.BytesIO(value) if kind == "file" else None)

if __name__ == "__main__":
    make(sys.argv[1])
