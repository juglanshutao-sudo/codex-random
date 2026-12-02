# Ancestry Lens release method recheck

Reviewer `/root/p11`, Linux x86_64, CPython 3.12.14, frozen `/tmp/final-review/P03` at `2e086f84`. Model SHA-256 `46366584eb16777d423ecb5fcf6c329427b3b7bad82e10e462fc41041ec90019`, sensitivity module `bf49e5d514fddddd0ff197fc60559c9354bbb57f549eeb6e6880fcb7e20b1d5e`.

**V1 findings closed.** I repeated the upper-endpoint test with ten weights of 0.1, a zero-mass tail and math.nextafter(1.,0.). draw_parents returned [9] instead of the invalid [10]. For [0,.25,0,.75,0] with uniforms [0,.25,nextafter(1.,0.)] it returned [1,3,3], all positive. The original JSON containing a 311-digit integer reliability now exits 2 with the stated open interval and no traceback.

```sh
python -B reproduce.py
python -B lens.py inspect examples/checkpoint.json --trace /tmp/p11/p03method/final-trace.csv
python -B lens.py inspect /tmp/p11/p03method/oversized.json
python -B -c 'from model import draw_parents; from math import nextafter; print(draw_parents([.1]*10+[0.],[nextafter(1.,0.)]))'
```

All 15 tests passed. Registered raw data reproduced as `bccafe8cea8b842bf219db3382fe6b5620192e5a8608a51c89422317c74b73c4`. The ordinary inspect command gave RMSE 0.029562395928314722, 29 founders and 2 resamples.

**New comparison audited.** I read sensitivity.py and the emitted 320 factorial rows plus 2,560 checkpoints. Aggregating the four weights [.2,.3,.25,.25] by family [0,1,0,2] gave effective diversity 2.8169014084507045, agreeing exactly with 1/(.45²+.3²+.25²). All checkpoint effective diversities were within [1, structural founders] with 1e−10 tolerance. I independently joined the four cells by seed, computed adaptive−always in each, subtracted off from on within each background, and averaged the high−low contrast across the 80 seeds. All four matched the artifact: 38.05 structural founders, 27.401650577961895 effective founders, −0.003396009426665664 RMSE, −0.475 resamples. The pre-resampling mass-weighted measure has a distinct label from the post-resampling structural count. Sampling whole aligned seed blocks preserves the factorial pairing. Factorial CSV SHA-256 `429f733980378a27f2f6662acbc4aadb73ef80d0860613fd122cb2c9678964c1`.

**Pass for this scope.** Both reported counterexamples are repaired. The restriction to synthetic schedules, two backgrounds and multinomial parent draws remains documented; the added comparisons are exploratory.
