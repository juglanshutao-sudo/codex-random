# P15 · Umbra Score V3 final review

Independent reviewer `/root/systems_review`. Product `20261201-7ef6eccb27-P15`, release snapshot `da354ed01579e2bb8232731a041492b2af9bb7f3`. I used Python 3.12.14 and Chromium 156.0.8078.79. The independent check is `python3 -B review_probe.py 15`, which serves temporary exports to Chromium on localhost.

## Observed evidence

- `python3 -B verify.py` exited 0 with 20 tests and reproduced rational projection evidence and bundled SVG assets. I compiled the normal example again and got binary-equal artwork files, 204 samples and a reported geometric bound of 0.004119 px without added samples. Chromium confirmed equal transforms at 0 and 8 s, largest transform delta 0.112259 around ±1 ms, and a maximum transform component mismatch of 0.000214 across all six timed stills. The stationary group displayed with reduced motion.
- Replaying the minimum-score depth edit changed near scale from 2 to 10/3 while every far transform stayed identical. A wrong plane order exited 2 and left both existing files byte-identical. The prior self-crossing `[[0,0],[5,4],[0,4],[4,0]]` cutout now also exits 2, naming edges 1 and 3 and leaving both files intact.
- I independently replayed the V1 overshoot fixture with the original ±2 square, 4 fps, depth 1→10 at 0.24 s, fixed lamp at z=0 and receiver depth 64. V3 added 34 samples and reported a 0.4977 px geometric bound under the 0.5 px tolerance. Chromium read a midpoint scale of 11.636463 against the exact 11.636364. At 1,001 evenly spaced times, observed maximum corner error was 0.497460 px. The package's smaller ±1 square is a distinct example with 23 inserted samples.
- A second supported 4 fps score moved the lamp and cutout on asynchronous key times, changed depth and scale and rotated through 350°→410°. At tolerance 0.2 px the compiler added 72 samples and reported a 0.1983 px bound. I compared all four exported corners at 1,001 actual Chromium times to a separate ray-plane and trigonometric calculation. The largest observed gap was 0.177376 px.

## Verdict

The release resolves the prior supported-score overshoot and rejects self-crossing shapes at validation. The normal artwork remains cohesive with no extra sampling, while the new tolerance gives demonstrably better geometric playback on rapid depth changes. The analytic bound applies to geometric interpolation in SVG units. The Chromium results are measurements of sampled playback, with browser precision and rasterization outside the analytic scope. No blocking issue found in the tested release scope.
