# Independent V1 acceptance review · RevisitCarry

**Changes required.** The two historical sample sets verified and the original payloads round-tripped. Two new archive cases exposed a false rejection of a resolvable chain and a false certification of an HTTP length mismatch.

Reviewer `/root/r_systems`, project `20261201-b50fa832-P11`, 2026-12-01 19:00–19:01 UTC. Private copy of `projects/revisit-carry--b50fa832--p11` from commit `fd18d996cd461fc6a3aadcdd7653fdc4cbb34419`, `revisitcarry.py` SHA-256 `e4fb5a1440c88b0e41b8dcb6aefc33b3e3c26a0d7be553b7e30d306b16cbc80a`. Linux x86_64, CPython 3.12.14, warcio 1.7.5, six 1.17.0.

| Acceptance item | Observed result |
|---|---|
| Documented export, verify and extract | Pass. All 15 supplied tests passed. The documented commands exported three records, verified two revisit edges and recovered the 29-byte rain log with expected SHA-256 `3d0717ec58b3693236837ca5c47615989c2ad5c5dcb58a98dfef4a5f8c9864ef`. |
| Real archive interoperability | Pass on two Heritrix pairs. `check_heritrix.py` checked four pinned files, compared headers and binary payloads through warcio and re-exported byte-identical archives. Both missing-origin commands exited 2. The 2013 result had 68,639 bytes and the 2014 result 75,331 bytes. |
| Ambiguity and altered body | Pass on independent inputs. Two equal URI/date/digest candidates returned an ambiguity diagnostic with both candidates. Changing one binary byte in the original without updating the declarations returned a conflict. Neither published a partial WARC. |
| Multi-hop resolution across algorithms | **Fail, medium.** A SHA-256 revisit's URI/date reference uniquely identifies an intermediate SHA-1 revisit. The original has the right bytes under both digests. Export incorrectly reports a conflict and withholds the delivery. |
| Explicitly inconsistent HTTP body length | **Fail, medium.** A nonempty 200 response with HTTP Content-Length 99, only 12 archived entity bytes and a WARC payload digest matching those 12 bytes passes all three commands. A consumer receives a body whose own captured HTTP framing demonstrates incompleteness. |

## Independent reproduction

The generator at `/tmp/systems-review.sLEbNA/p11_probe.py` emits WARC/1.1 with CRLF line endings, correct WARC block lengths and record terminators. The body is exactly `b'local\x00data\xff\n'`, SHA-256 `fe5cd85c6a3b84c07ba969ace4a9a406b284908b641ae9218e6a01172d3d8676`. All three targets are `https://test.invalid/document`. IDs have the prefix `<urn:uuid:aaaaaaaa-aaaa-4aaa-8aaa-` and twelve-digit suffixes 0, 1 and 2. The seed is ID 2. All digests use hexadecimal.

1. ID 0, date `2025-07-01T00:00:01.10Z`, is an HTTP/1.1 200 response with `Content-Type: application/octet-stream`, `Content-Length: 12`, the body above and its SHA-1 WARC-Payload-Digest.
2. ID 1, date `2025-07-02T00:00:02.574000Z`, is an identical-payload-digest revisit with an empty block, a SHA-1 of that body, and an explicit WARC-Refers-To ID 0.
3. ID 2, date `2025-07-03T00:00:02Z`, is an empty-block revisit of the same profile. Its reference pair is the shared target URI and `2025-07-02T00:00:02.574Z`. The V1 `control.warc` declares the SHA-1 and `cross.warc` declares the SHA-256 of the same body on this final record. The control resolves both edges. For `http-short.warc`, change the HTTP header in the control from 12 to 99, preserving the enclosing WARC block length and payload digest.

```sh
python3 -B -m unittest discover -s tests -v
PYTHONPATH=/tmp/ember-p11/lib python3 -B tools/check_heritrix.py /workspace/scratch/warc-samples
python3 -B revisitcarry.py export fixtures/a-original.warc fixtures/b-revisits.warc.gz --seeds fixtures/seeds.txt --out delivery
python3 -B revisitcarry.py verify delivery
python3 -B revisitcarry.py payload delivery --id '<urn:uuid:00000000-0000-4000-8000-000000000003>' --out rain.txt
```

For each independent input run `python3 revisitcarry.py export ARCHIVE --seeds seed --out NEW_DIRECTORY`. SHA-256 of `cross.warc` is `a3cef0446fd44f1afaab019bdd1fb09a3589800bb91ad695d2ff439749b05893`, and of `http-short.warc` is `fa45a808529e46d2a3ccdcfb6ec744d9196f015d22659bda0bcde5f3705011ab`.

```text
cross.warc       exit 2   conflict: capture key found but no digest agrees   candidates 1
control.warc     exit 0   verified 3 records, 2 revisits
ambiguous.warc   exit 2   ambiguous: target/date and digest                 candidates 2
damage.warc      exit 2   conflict: revisit digest disagrees with origin bytes
http-short.warc  exit 0   verified 3 records, 2 revisits
http-short payload        12 bytes, sha256 fe5cd85c6a3b84c07ba969ace4a9a406b284908b641ae9218e6a01172d3d8676
```

At `revisitcarry.py:284`, capture-key narrowing compares the candidate's local declaration or precomputed response hashes. Intermediate revisit records carry no computed hashes. Resolve their terminal bytes before filtering on a different algorithm, keeping cycle detection, terminal checks and candidate ambiguity. At `revisitcarry.py:203`, the entity size is derived solely from the enclosing block. Check usable HTTP response-length information against actual archived bytes under the applicable HTTP framing rules, while allowing header-only revisits. Both defects require a fresh snapshot and independent retest.
