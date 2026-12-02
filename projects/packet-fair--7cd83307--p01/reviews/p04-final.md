# P01 final independent reproduction retest

Reviewer task /root/p04. Frozen /tmp/final-review/P01 at c631112, Linux x86_64 CPython 3.12.14. clocklab.py SHA-256 b7008690924a3df2694014fdc2577305d52d14c71f9d229b86df863d1719e511. experiment.py 9f7d69f6b07a66f449207701f602ce3b75d7ec88ef9803eb97e0026d9794e7be. sensitivity.py 2f6b808f8f4bfa2217e799fd1728e4cd0f8fed3329866b18534d0346c8a2630d.

**Decision — pass the prior reproduction finding and the release checks.** I replayed the V1 input-overwrite counterexample against each of service.csv and summary.json, with each destination an exact path, symbolic link or hard link to the source. Each of the six normal CLI invocations returned 2, preserving the input bytes and the contents of the other pre-existing export.

```sh
d=$(mktemp -d)
printf 'arrival,flow,bytes\n0,a,7\n2,b,4\n' > "$d/service.csv"
printf 'prior' > "$d/summary.json"
python3 -B clocklab.py "$d/service.csv" --out "$d"
cat "$d/service.csv" "$d/summary.json"
python3 -B -m unittest -q
python3 -B clocklab.py examples/burst.csv --quantum 300 --horizon 1200 --out "$d/replay"
python3 -B experiment.py --out "$d/study"
python3 -B sensitivity.py --out "$d/sensitivity"
python3 -B clocklab.py examples/latency-reversal.csv --horizon 6000 --quantum 1500 --out "$d/witness"
```

All ten repository tests passed. I compared file lists and every byte of all four output directories with their evidence/ counterparts: nine exported CSV/JSON files matched. The quantum sweep contained 144 rows. Independently reading C's two service records from witness/service.csv yielded RR wait 299 and DRR wait 2999. The README distinguishes the two original equivalent control inputs and 24 more diverse controls. All values describe the specified discrete-event model and traffic.
