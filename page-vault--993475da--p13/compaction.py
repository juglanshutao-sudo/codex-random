"""Publish a verified copy of every recoverable generation, omitting unreachable pages."""
import hashlib
from itertools import zip_longest
import os
from pathlib import Path
import tempfile

from engine import Vault, sync_directory
from format_pages import Corrupt, PAGE, encode_node, field, root_image, write_at


def compact(source, destination, hook=lambda event: None):
    """Copy an open, locked Vault to a new file; never replace an existing path."""
    target = Path(destination)
    if os.path.lexists(target):
        raise FileExistsError(f"destination already exists: {target}")
    source.check()
    slots = [slot for slot in source.slots if slot["valid"]]
    source_stat = os.fstat(source.fd)
    with tempfile.NamedTemporaryFile(dir=target.parent, prefix=".page-vault-compact-") as stage:
        fd = stage.fileno()
        os.ftruncate(fd, 2 * PAGE)
        relocated = {}

        def copy_page(old):
            if old == 0:
                return 0
            if old in relocated:
                return relocated[old]
            node = source._node(old)
            items = node.items if node.leaf else [(key, copy_page(child)) for key, child in node.items]
            address = 2 + len(relocated)
            image = encode_node(address, node.leaf, items)
            write_at(fd, image, address * PAGE)
            relocated[old] = address
            return address

        for slot in slots:
            address = copy_page(slot["root"])
            image = root_image(slot["generation"], address, slot["keys"])
            write_at(fd, image, slot["slot"] * PAGE)
        os.fsync(fd)
        hook("file-synced")

        # Reopen independently, walk both trees and compare ordered records before publication.
        with Vault(stage.name) as copy:
            if [s["valid"] for s in source.slots] != [s["valid"] for s in copy.slots]:
                raise Corrupt("staged copy lost a recoverable root")
            generations = []
            for old in slots:
                new = copy.slots[old["slot"]]
                if (new["generation"], new["keys"]) != (old["generation"], old["keys"]):
                    raise Corrupt("staged root metadata differs")
                digest = hashlib.sha256()
                for left, right in zip_longest(source._scan_root(old["root"]), copy._scan_root(new["root"])):
                    if left != right:
                        raise Corrupt("staged data differs from source")
                    key, value = left
                    digest.update(field(key.encode()) + field(value.encode()))
                generations.append({"generation": old["generation"], "keys": old["keys"],
                                    "rows_sha256": digest.hexdigest()})
            stage_stat = os.fstat(fd)
            hook("verified")
            # link is an atomic no-clobber publication even when another caller raced the check.
            os.link(stage.name, target)
            hook("linked")
            try:
                sync_directory(target.parent)
            except OSError as exc:
                raise OSError(f"{target}: verified file linked; directory sync failed; "
                              "name durability is unknown") from exc
            hook("directory-synced")
    return {"generation": source.generation, "verified_generations": sorted(generations, key=lambda s: s["generation"]),
            "copied_data_pages": len(relocated), "source_bytes": source_stat.st_size,
            "destination_bytes": stage_stat.st_size, "bytes_saved": source_stat.st_size - stage_stat.st_size,
            "source_allocated_bytes": source_stat.st_blocks * 512,
            "destination_allocated_bytes": stage_stat.st_blocks * 512}
