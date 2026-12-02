"""Exercise CLI compaction, both recovery generations, and the name publication boundary."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from compaction import compact
from engine import Vault, create
from format_pages import PAGE

SCRIPT = Path(__file__).resolve()


def oracle_digest(rows):
    digest = hashlib.sha256()
    for pair in sorted(rows.items(), key=lambda pair: pair[0].encode()):
        for text in pair:
            data = text.encode()
            digest.update(len(data).to_bytes(2, "big"))
            digest.update(data)
    return digest.hexdigest()


def main():
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        source, target = folder / "history.pv", folder / "small.pv"
        create(source)
        state = {f"bin-{n:03}": f"original:{n}" for n in range(192)}
        state.update({"e\u0301": "", "é": "\0", "存货": "4"})
        with Vault(source, True) as db:
            db.batch([["put", k, v] for k, v in state.items()])
            for epoch in range(24):
                updates = []
                for i in range(epoch % 5, 192, 5):
                    key, value = f"bin-{i:03}", f"counted:{epoch}:{i}"
                    updates.append(["put", key, value])
                    state[key] = value
                db.batch(updates)
            previous = state.copy()
            deleted = [f"bin-{n:03}" for n in range(0, 140, 2)]
            db.batch([["del", k] for k in deleted] + [["put", "存货", "7"]])
            for k in deleted:
                del state[k]
            state["存货"] = "7"

        source_hash = hashlib.sha256(source.read_bytes()).hexdigest()
        proc = subprocess.run([sys.executable, "-B", str(SCRIPT.with_name("vault.py")),
                               str(source), "compact", str(target)], capture_output=True, text=True, check=True)
        receipt = json.loads(proc.stdout)
        original_gen = receipt["generation"]
        assert receipt["verified_generations"] == [
            {"generation": gen, "keys": len(model), "rows_sha256": oracle_digest(model)}
            for gen, model in ((original_gen - 1, previous), (original_gen, state))
        ]
        with Vault(target) as db:
            assert list(db.scan()) == sorted(state.items()) and db.generation == original_gen
        assert receipt["bytes_saved"] > 0
        assert target.stat().st_blocks < source.stat().st_blocks

        # Damage only the copied newest root and check every row of its true predecessor.
        fallback = folder / "fallback.pv"
        shutil.copyfile(target, fallback)
        with fallback.open("r+b") as file:
            file.seek(original_gen % 2 * PAGE)
            file.write(b"!")
        with Vault(fallback) as db:
            assert db.generation == original_gen - 1 and list(db.scan()) == sorted(previous.items())

        process_cuts = []
        for cut in ("file-synced", "verified", "linked", "directory-synced"):
            attempt = folder / f"cut-{cut}.pv"
            proc = subprocess.run([sys.executable, "-B", str(SCRIPT), "child", str(source), str(attempt), cut])
            assert proc.returncode == 82
            present = attempt.exists()
            assert present == (cut in ("linked", "directory-synced"))
            if present:
                with Vault(attempt) as db:
                    assert list(db.scan()) == sorted(state.items())
            process_cuts.append({"event": cut, "exit": proc.returncode, "destination_visible": present})

        with Vault(target, True) as db:
            db.batch([["put", "存货", "independent"]])
        with Vault(source) as db:
            assert db.get("存货") == "7" and db.generation == original_gen
        assert hashlib.sha256(source.read_bytes()).hexdigest() == source_hash
        return {"receipt": receipt, "source_sha256_pre_and_post": source_hash,
                "damaged_newest_copy_recovered_rows": len(previous),
                "copy_next_generation": original_gen + 1, "source_generation_after": original_gen,
                "process_cuts": process_cuts}


if __name__ == "__main__":
    if sys.argv[1:2] == ["child"]:
        def cut(event):
            if event == sys.argv[4]:
                os._exit(82)
        with Vault(sys.argv[2]) as db:
            compact(db, sys.argv[3], cut)
        raise AssertionError("unreached failpoint")
    result = main()
    if sys.argv[1:2] == ["--verify"]:
        baseline = json.loads(Path(sys.argv[2]).read_text())
        # Allocation can change even on the same filesystem across repeated runs.
        for record in (baseline, result):
            receipt = record["receipt"]
            source_blocks = receipt.pop("source_allocated_bytes")
            copy_blocks = receipt.pop("destination_allocated_bytes")
            assert 0 < copy_blocks < source_blocks
        assert result == baseline, "logical evidence differs"
        print("Matched recorded generations, hashes, byte lengths and process cuts; "
              "allocated disk use also decreased.")
    else:
        print(json.dumps(result, ensure_ascii=False, indent=2))
