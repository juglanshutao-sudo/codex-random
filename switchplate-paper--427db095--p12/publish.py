"""Publish a proof suite with rollback of already replaced files on I/O failure."""
import os
import shutil


def publish(staged, output):
    files = sorted(staged.iterdir())
    # mkdir is exclusive on all platforms. Stores backups on the destination volume.
    lock = output / '.switchplate-publish'
    try:
        lock.mkdir()
    except FileExistsError:
        raise OSError(f'export already active or interrupted; inspect {lock}') from None
    restored = True
    published = []
    try:
        for file in files:
            dest = output/file.name
            if dest.is_symlink() or (dest.exists() and not dest.is_file()):
                raise OSError(f'expected regular output file at {dest}')
            if dest.is_file():
                shutil.copy2(dest,lock/file.name)
        try:
            for file in files:
                os.replace(file,output/file.name)
                published.append(file.name)
        except BaseException:
            # Only undo successful operations. Leave any pre-existing obstruction intact.
            try:
                for name in reversed(published):
                    backup = lock/name
                    if backup.exists():
                        os.replace(backup,output/name)
                    else:
                        (output/name).unlink()
            except OSError as err:
                restored = False
                raise OSError(f'rollback interrupted; remaining backups in {lock}: {err}') from err
            raise
    finally:
        if restored:
            shutil.rmtree(lock)
