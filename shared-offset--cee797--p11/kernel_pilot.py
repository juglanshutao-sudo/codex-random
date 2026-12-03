"""Measure descriptor aliasing with actual kernel calls in a private temporary directory."""
import errno
import json
import os
from pathlib import Path
import tempfile


def measure(path):
    fd = os.open(path, os.O_RDONLY)
    alias = os.dup(fd)
    branch = os.open(path, os.O_RDONLY)
    read_gate, write_gate = os.pipe()
    read_reply, write_reply = os.pipe()
    try:
        os.set_inheritable(alias, False)
        # Use the default inheritable=True variant; dup2(i,i) must leave FD_CLOEXEC alone.
        os.dup2(alias, alias)
        unchanged = not os.get_inheritable(alias)
        pid = os.fork()
        if pid == 0:
            os.close(write_gate)
            os.close(read_reply)
            try:
                if os.read(read_gate, 1) != b'!':
                    os._exit(2)
                os.set_inheritable(alias, True)
                os.write(write_reply, os.read(alias, 1) + os.read(branch, 1))
            except BaseException:
                os._exit(3)
            os._exit(0)
        os.close(read_gate)
        os.close(write_reply)
        first = os.read(fd, 1)
        os.write(write_gate, b'!')
        _, status = os.waitpid(pid, 0)
        child = os.read(read_reply, 2)
        assert os.waitstatus_to_exitcode(status) == 0 and len(child) == 2
        try:
            os.dup2(-1, alias)
        except OSError as error:
            assert error.errno == errno.EBADF
        else:
            raise AssertionError("invalid source unexpectedly duplicated")
        return dict(parent_first=first.decode(), child_alias=chr(child[0]),
                    child_separate=chr(child[1]), parent_after_bad_dup2=os.read(alias, 1).decode(),
                    separate_offset=os.lseek(branch, 0, os.SEEK_CUR),
                    same_fd_preserves_cloexec=unchanged,
                    child_flag_change_is_private=not os.get_inheritable(alias))
    finally:
        for handle in (fd, alias, branch, write_gate, read_reply):
            os.close(handle)


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as tmp:
        sample = Path(tmp) / 'letters'
        sample.write_bytes(b'abcdef')
        result = measure(sample)
        assert result == dict(parent_first='a', child_alias='b', child_separate='a',
                              parent_after_bad_dup2='c', separate_offset=1,
                              same_fd_preserves_cloexec=True, child_flag_change_is_private=True)
        print(json.dumps(result, indent=2))
