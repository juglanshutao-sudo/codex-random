# Marginalia V3 · Independent final retest

Reviewer /root/p02, author of the V1 persistence finding. Reviewed commit e478c5bb5fb3453294f03ba1928bda4c86bdff94 on CPython 3.12.14, Linux x86_64. Verified all 28 files in /tmp/final-review/P11 byte-for-byte against the Git subtree projects/margin-mystery--7cd83307--p11 at that revision. project.json identifies V3. All seven entries in history/v3.sha256 passed, including marginalia.py 0190ca7deacb58c92a46bdda6e1d4887cb546f1fc2bf6a2178550ede30a2e5b8 and engine.py 6b92f0709aad3fa294cfdd07c2aeca54ba84855737306b8839f37b6f39a8f290.

## Autosave and readback

Ran a real subprocess against both frozen versions. At its first prompt the old destination was a valid saved JSON. The test renamed it to retain the previous record, replaced its pathname with a directory, entered the specified move and then a new save destination with a space in its name. This reproduces the V1 failure at the automatic write after acceptance, independent of file permission model.

| Release and move after fault | Process | Readback at replacement path |
| --- | --- | --- |
| V1, ink AB | Exit 2 | No rescue file |
| V3, ink AB | Exit 0 | Open, exactly one filed answer, 12 possible readings |
| V3, bind ACDB following a previously saved ink AB | Exit 0 | Sealed misbound ACDB, same one interview, 12 readings |

Both V3 cases printed the recoverable warning. Reopening the rescued open case and filing BACD retained the original entry and identified entry 1 as the conflict. The sealed case preserved its final move. The V1 to V3 reproduction can be rerun in either frozen directory as follows, repeating with SEALED=1 for the final-binding check.

```sh
SEALED=0 python -B - <<'PY'
import json, os, pathlib, subprocess, sys, tempfile
with tempfile.TemporaryDirectory() as tmp:
    root = pathlib.Path(tmp)
    dst, other = root/'desk.json', root/'replacement desk.json'
    p = subprocess.Popen([sys.executable,'-Bu','marginalia.py','play','--seed','plum','--save',str(dst)],
                         stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
    def prompt():
        text = ''
        while not text.endswith('bench> '):
            c = p.stdout.read(1)
            if not c: raise RuntimeError(text)
            text += c
    prompt()
    sealed = os.environ['SEALED']=='1'
    if sealed:
        p.stdin.write('ink AB\n'); p.stdin.flush(); prompt()
    dst.rename(root/'last.json'); dst.mkdir()
    move = 'bind ACDB' if sealed else 'ink AB'
    out, err = p.communicate(f'{move}\nledger\nsave {other}\nquit\n')
    print(p.returncode, other.exists(), out, err)
    if other.exists():
        print(subprocess.check_output([sys.executable,'-B','marginalia.py','replay',str(other),'--json'],text=True))
PY
```

## Independent ending checks

The recovered ACDB with ink AB had a hypothetical ink CD exhibit. C precedes D in ACDB and follows D in the original ADBC; both had satisfied the recorded ink AB. The saved record contained only the original interview. The packaged ambiguous run uses seam AB and appropriately selects a different distinguishing interview, ink BC. Replayed both packaged endings and matched the JSON artifacts exactly. In the certified ADBC replay, the admitted readings ABCD, CBDA, ACBD each violate precisely the omitted proof entry (1, 2, 3 respectively) when the remaining certificate entries are checked against independent string projections and adjacency tests.

```sh
sha256sum -c history/v3.sha256
PYTHONDONTWRITEBYTECODE=1 python -m unittest -v
python -B history/verify_exhibits.py | cmp - evidence/v3-exhibits.json
python -B marginalia.py replay examples/plum.json --json | cmp - evidence/plum-proof.json
python -B marginalia.py replay examples/ambiguous.json --json | cmp - evidence/ambiguous-proof.json
```

Eight tests passed. The audit reproduced 144 cases per ending category, 288 hypothetical and 144 filed separating questions, and 552 valid proof omissions. Post-game exhibits retained their status as explanations without spending the player's interview budget.

**Decision: pass.** The V1 defect is closed for both live and sealed cases, and the new contrasting-reading exhibit addresses the identified gameplay gap. A failed save still needs another writable destination, which the game now allows the player to supply while the accepted data remains live.
