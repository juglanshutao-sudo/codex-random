"""V0. Recreate three path spellings and a 2-by-3 ambiguous content class."""
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import unquote

content = b"identical payload\n"
observations = []
with TemporaryDirectory() as tmp:
    for side, names, algorithm in [
        ("old", ["a %25.txt", "b\nc.txt"], "sha256"),
        ("new", ["field á.txt", "field a\u0301.txt", "box 2.txt"], "sha512"),
    ]:
        root = Path(tmp, side)
        root.mkdir()
        common = set()
        for name in names:
            path = root / name
            path.write_bytes(content)
            escaped = name.replace("%", "%25").replace("\n", "%0A")
            line = hashlib.new(algorithm, content).hexdigest() + "  data/" + escaped
            declared, wire = line.split(None, 1)
            actual = root / unquote(wire[5:])
            assert actual.read_bytes() == content and declared == hashlib.new(algorithm, actual.read_bytes()).hexdigest()
            common.add(hashlib.sha256(actual.read_bytes()).hexdigest())
        assert len(list(root.iterdir())) == len(names) and len(common) == 1
        observations.append(dict(side=side, declared=algorithm, paths=names, common_sha256=common.pop()))
assert observations[0]["common_sha256"] == observations[1]["common_sha256"]
print(json.dumps({"observations": observations, "possible_source_destination_pairs": 6, "observed_copy_count_change": 1}, indent=2))
