# P11 independent final recheck

Reviewer /root/p08. Reviewed frozen candidate c760b0393ddcf3e437c50f019776dc2c7d8678b0 against 671712eaa50845642e8cf6c3acf104825eabc512. Linux, CPython 3.12.14. Read the original review, certificate replay, finite model construction, parser and CLI. I had no implementation role. All ten bundled groups passed with PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest -v. Generated the following files in a temporary directory and used separate CLI processes.

## P11-R14-1 closed

Generated 320 equations x0=x1 through x319=x320, followed by the single query ? x0=x0. For each frozen implementation ran kiln.py solve chain.eq --certificate chain.json and kiln.py verify chain.eq chain.json. Then independently ran the candidate verifier against both JSON files.

| Revision | Actual steps | Actual bytes on disk | Certificate SHA-256 |
| --- | ---: | ---: | --- |
| 671712e | 51,681 | 1,077,398 | f1f88ec9cb2e176e2fc290a530e59675adae040ac5f17d4478b283695a591541 |
| c760b03 | 960 | 15,865 | c8cdec1d858e8c6503cc39a84e49f804e65cea04669e4c7db974510f10e9dc90 |

Replay accepted the single query and the complete finite model for both files. This closes the reported unrelated-query chain case and demonstrates old certificate compatibility for that input.

## Fresh worksheet and total function behavior

~~~text
a=b
k(a,c)=d
f(d)=c
? k(a,c)=k(b,c)
? c=d
~~~

Solve returned entailed and unentailed, respectively. The model's three domain elements were 0, 2, 3, with a=b=0, c=2, d=3. Its two non-default rows were f(3)=2 and k(0,2)=3. Checked 20 expressions against an independently constructed total table through repeated --term arguments, covering the four constants, all three unary inputs, all nine binary input pairs, and four previously absent nested terms. k(f(a),f(d)) evaluated to 3, f(k(b,f(d))) to 2, f(f(d)) and k(k(c,c),k(c,c)) to 0. The model satisfied every input equation and separated c and d. Unknown z, wrong-arity k(d), and the trailing-token expression f(d) extra each failed with status 2.

## Forged countermodels

Starting from the saved valid certificate, produced three independent alterations. For each one both verify and model --term 'f(a)' returned status 2, wrote no model to stdout, and diagnosed the expected inconsistency.

- Added a legitimate reflexive membership proof for term 6, k(b,c), and made it represent its own class. Its input tuple is equivalent to k(a,c)'s, but the claimed output differs. Diagnostic was “model assigns multiple values to an application”.
- Gave b (term 1) its own class with a legitimate reflexive membership proof. The class table then fails a=b. Diagnostic was “model violates an input equality”.
- Changed the recorded verdict on c=d to true. Diagnostic was “incorrect verdict”.

Candidate passes the independently reproduced chain regression, worksheet replay, total model evaluation and forged-witness checks. The chain measurements concern this workload; the implementation's documented limitations for large query explanations still apply.
