"""Recreate the reviewer's failure and inject two independent I/O failures on disposable editions."""
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import tempfile
from unittest.mock import patch
import contextlib
import io

import publish
import siren


def stamps(path):
    if not path.exists():
        return None
    return {str(p.relative_to(path)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in path.rglob("*") if p.is_file()}


def fails(action):
    try:
        action()
    except (OSError,ValueError,KeyError) as e:
        return str(e)
    raise AssertionError("An injected failure should prevent publication")


def verify():
    score=siren.read_score(Path(__file__).with_name("score.json"))
    with tempfile.TemporaryDirectory() as t, contextlib.redirect_stdout(io.StringIO()):
        root=Path(t)
        released, fresh=root/"release",root/"new"
        def write(s,d):
            siren.render(s,d,24000,4)
        write(score,released)
        (released/"pencilled-note.txt").write_text("keep my rehearsal notes")
        old=stamps(released)
        bad=deepcopy(score)
        bad["speed"][0][1]+=.25
        del bad["subtitle"]
        for where in (released,fresh):
            assert "subtitle" in fails(lambda:write(bad,where))
        assert stamps(released)==old and not fresh.exists()
        write_wav=siren.wavfile.write
        def write_failure(path,*args):
            if path.name.startswith("chapter-"):
                raise OSError("injected ENOSPC after four WAV files")
            return write_wav(path,*args)
        with patch.object(siren.wavfile,"write",write_failure):
            for where in (released,fresh):
                assert "ENOSPC" in fails(lambda:write(score,where))
        assert stamps(released)==old and not fresh.exists()
        # Fail the portable second rename, after moving aside the old edition.
        replace=os.replace
        def commit_failure(src,dst):
            if Path(src).name=="complete" and dst==released:
                raise OSError("injected directory-install failure")
            return replace(src,dst)
        with patch.object(publish,"exchange",return_value=False), patch.object(publish.os,"replace",commit_failure):
            assert "install" in fails(lambda:write(score,released))
        assert stamps(released)==old
        revised=deepcopy(score)
        revised["rings"][0]["id"]="new-keel"
        revised["speed"][2][1]*=1.25
        write(revised,released)
        assert (released/"stem-new-keel.wav").is_file() and not (released/"stem-keel.wav").exists()
        assert (released/"pencilled-note.txt").read_text()=="keep my rehearsal notes"
        write(score,fresh)
        assert not list(root.glob(".ferry-edition-*"))
        assert (fresh/"dawn.wav").read_bytes()!=(released/"dawn.wav").read_bytes()
        return dict(missing_subtitle_old_unchanged=True,missing_subtitle_new_absent=True,
                    after_four_WAVs_failure_old_unchanged=True,after_four_WAVs_failure_new_absent=True,
                    failed_directory_swap_rolled_back=True, successful_retry=True,sidecar_preserved=True,
                    renamed_stem_obsolete_file_removed=True,staging_directories_left=0)


if __name__=="__main__":
    print(json.dumps(verify(),indent=2))
