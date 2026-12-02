# Source of the catalog record

`tournier.mrc` is the complete, unmodified 1,123-byte member `pymarc-5.3.1/test/utf8_with_leader_flag.dat` from the pymarc 5.3.1 source distribution. It describes Paul Tournier's *Escape from loneliness*, with 001 value “2” and source agency PPT-M in field 040. Its 240 field retains decomposed accents on the French uniform title. The release includes this file under its BSD-2-Clause distribution license. The upstream notice accompanies the fixture in [PYMARC-LICENSE.txt](PYMARC-LICENSE.txt). [PyPI release and source download](https://pypi.org/project/pymarc/5.3.1/#files)

| SHA-256 | Artifact |
| --- | --- |
| `d289233d7298aeae45d976081710391cf21e754f73928132508b8adfe8ea0b49` | pymarc-5.3.1.tar.gz |
| `437fced93dfb24a24cbace4a694c47a6de086e6db618cb6e0afcbaede5def3d5` | original member and bundled tournier.mrc |

To verify from the upstream archive on a machine with network access, run these commands from the project directory. The CLI and tests use the included fixture offline.

```sh
python3 -m pip download pymarc==5.3.1 --no-deps --no-binary :all: -d /tmp/folio-src
sha256sum /tmp/folio-src/pymarc-5.3.1.tar.gz
tar -xOf /tmp/folio-src/pymarc-5.3.1.tar.gz pymarc-5.3.1/test/utf8_with_leader_flag.dat | cmp - examples/tournier.mrc
```

The separate permuted-order, repeated-subfield test in tests/test_folio.py is a hand-constructed structural fixture. The demo edits and corrupts local copies of the published record.
