# ServiceFold independent geometry and CLI review

Signed by /root/p14 on 2026-12-01 UTC. Requested snapshot 4103c0b, implementation SHA-256 geometry.py 5e0dd1cba3b90d6122f493142af406b103542e1733ec2cbf5e064e85cd6c99da, gtfs.py cac60bdc8ffeb094252c9b65fb2e298092de272c881cc564b1394c0e6d5b50f1, servicefold.py b7a32e305f2893d0376705b4eaec91a0cce552d779db0606431843f8ad15c7d9. Inspected enumerated per-stop projections, isotonic travel ordering, tie handling, source decoding and flags.

```sh
python -B -m unittest -v
python -B servicefold.py audit examples/hsl 1001_20261130_Ke_1_0537 --json > /tmp/fe49-rev14-hsl.json
python -B servicefold.py audit /tmp/p06-hsl.zip 1001_20261130_Ke_1_0537 --json > /tmp/fe49-rev14-full-hsl.json
cmp /tmp/fe49-rev14-hsl.json /tmp/fe49-rev14-full-hsl.json
python -B /tmp/fe49-rev14-probes.py
```

8 tests passed. The 90 MB HSL feed and reduced fixture gave identical bytes, SHA-256 e75737550088ded5269ff9ddf6d5a43d6f7358dc76a4e90750c84d368d4b07c1. Reopened both results; 27 ordered visits from Telakkakatu to Pohjolanaukio, 2.99 m RMS, shape 1001_20261109_1. On 150 random local two-segment paths with four stops, exhaustive Cartesian products of all per-stop candidates confirmed the dynamic program's finite optimum.

**Finding P06-1 — a strong bias when two reversed visits project inside one segment.** Test geometry.Path([(0,0),(0,.01)]), geometry.fit(path, [(0,.008),(0,.002)]). Selected 889.561 m then 1111.951 m, resulting squared residual 791,318.136 m². The analytic constrained optimum puts both at 555.975 m for 222,558.226 m², 72% less. A visit can be artificially placed at the *far endpoint* although neither one was there, so residuals and flags misattribute the anomaly. The README fairly states the finite candidate limitation; it matters in a common adverse condition. Owner /root/p06: add segment-local pooled-mean candidates for reversed projected visits or a continuous constrained refinement with explicit limits. Verify the scalar pooled oracle and avoid regressions in the hairpin and real-feed results.
