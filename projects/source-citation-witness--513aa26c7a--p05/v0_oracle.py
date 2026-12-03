"""Independently build the tree with Git in a disposable repository."""
import os
import subprocess
import tempfile
from pathlib import Path

from objects import object_hash, tree_hash


def git(root, *args, data=None):
    return subprocess.check_output(["git", "-C", root, *args], input=data)


def check():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        git(root, "init", "-q", "--object-format=sha1")
        (root / "fan").mkdir()
        (root / "fan" / "run").write_bytes(b"exit 0\n")
        (root / "fan" / "run").chmod(0o755)
        (root / "fan.c").write_bytes(b"abc")
        os.symlink("fan.c", root / "link")
        git(root, "add", "-f", "--", ".")
        def blob(data):
            result = object_hash(b"blob", data)
            assert result.hex() == git(root, "hash-object", "--stdin", data=data).decode().strip()
            return result
        sub = tree_hash([(b"100755", b"run", blob(b"exit 0\n"))])
        actual = tree_hash([(b"40000", b"fan", sub), (b"100644", b"fan.c", blob(b"abc")),
                            (b"120000", b"link", blob(b"fan.c"))])
        oracle = git(root, "write-tree").decode().strip()
        print(git(root, "ls-tree", "-rt", oracle).decode(), end="")
        assert actual.hex() == oracle
        print("exported dir", actual.hex(), "git write-tree", oracle)
        empty = "4b825dc642cb6eb9a060e54bf8d69288fbee4904"
        assert tree_hash([]).hex() == empty == git(root, "mktree", data=b"").decode().strip()
        print("empty SWH dir", empty)
        # Git ignores empty directories in its index. Explicit mktree retains them.
        parent = git(root, "mktree", data=f"040000 tree {empty}\tempty\n".encode()).decode().strip()
        assert tree_hash([(b"40000", b"empty", bytes.fromhex(empty))]).hex() == parent
        print("empty child parent", parent)


if __name__ == "__main__":
    check()
