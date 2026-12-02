"""Measure file body bytes read for hashing in a deterministic repeated-path trace."""
import hashlib
import json
from pathlib import Path
import platform
import tarfile
import tempfile
from unittest.mock import patch

from fixtures import archive
from lineage import replay


def measure():
    with tempfile.TemporaryDirectory() as directory:
        paths = []
        for sequence in (1, 2):
            path = Path(directory) / f"{sequence}.tar"
            paths.append(path)
            members = [(f"pkg/f{i:04d}", "file", f"{i:04d}{sequence}" * 3200)
                       for i in range(512)]
            path.write_bytes(archive(members))

        count = 0
        original_read = tarfile.ExFileObject.read

        def count_read(stream, size):
            nonlocal count
            data = original_read(stream, size)
            count += len(data)
            return data

        with patch.object(tarfile.ExFileObject, "read", count_read):
            result = replay(paths, 2, "pkg/f0255")
        del result["layers"]  # Temporary paths vary between runs.
        digest = hashlib.sha256(json.dumps(result, sort_keys=True).encode()).hexdigest()
        return {"python": platform.python_version(), "paths_per_layer": 512, "layers": 2,
                "regular_file_size": 16000, "query": "pkg/f0255", "payload_bytes_read": count,
                "query_result_sha256": digest}


if __name__ == "__main__":
    print(json.dumps(measure(), indent=2))
