# Reproduce the Cord Exchange and Relay Hex browser review

Use Bash on Linux with Git, tar, GNU coreutils, Python 3, Playwright for Python, and Chromium at `/usr/bin/chromium`. The verified environment used Python 3.12.14, Playwright 1.62.0 and Debian Chromium 156.0.8078.79. Each driver starts its own HTTP server on a free loopback port. On Debian the browser package is `chromium`. If Python needs a fresh environment, run `python3 -m venv /tmp/a83f-review-venv`, `source /tmp/a83f-review-venv/bin/activate`, then `python3 -m pip install 'playwright==1.62.0'`.

Run the following from the root of a checkout containing both published project directories. The drivers use the fixed path `/tmp/a83f-visual-final`. A run writes its screenshots there. Use an empty directory for a clean reproduction.

```bash
set -euo pipefail
repo=$(pwd -P)
run=/tmp/a83f-visual-final
cord=cord-exchange--a83f6b--p09
relay=relay-hex--a83f6b--p10
cord_sha=054289f858d4b6bf41ec82877cdad407a9b5d98a
relay_sha=ab995157690c1403b587d3f289f974c13ac896a2
mkdir -p "$run"
cp "$repo/$cord/docs/reviews/visual-final-evidence/"{probe,full,advanced}.py "$run/"

if git cat-file -e "$cord_sha^{commit}" 2>/dev/null &&
   git cat-file -e "$relay_sha^{commit}" 2>/dev/null; then
  git archive "$cord_sha" "$cord" | tar -x -C "$run"
  git archive "$relay_sha" "$relay" | tar -x -C "$run"
else
  cp -R "$repo/$cord" "$repo/$relay" "$run/"
fi
cd "$run"
expected=39e912eb8af3f3ec7b3988cc9164577a0bb28dd37f59cb97650d5e4844644593
actual=$(sha256sum "$cord"/{index.html,style.css,engine.js,desk.js,benchmark.js,evidence/v3-dispatch.json} \
                   "$relay"/{index.html,style.css,engine.js,match.js,app.js,evidence/fork-study.json} | sha256sum)
test "${actual%% *}" = "$expected"
```

The checksum covers both playable applications and the two action inputs. It also verifies a release checkout that lacks the original development commits. The P09 archive contains `evidence/v3-dispatch.json` with the two Closing bell action sequences. The P10 archive contains `evidence/fork-study.json` with the 28-move tactical position. Both drivers read these files directly from the extracted projects.

| Run from `/tmp/a83f-visual-final` | Output in that directory | Expected result |
|---|---|---|
| `python3 full.py cord` | `cord-1280.png`, `cord-390.png` | Beat-six screenshots. Morning desk finishes 3/3 in 18 beats and Market rush 6/6 in 31. |
| `python3 full.py relay` | `hex-1280.png`, `hex-390.png` | Desktop Copper wins in 13 moves and phone Mint in 14. Enter and Tab retain move-record navigation. |
| `python3 advanced.py` | `dispatch-phone.png`, `hex-fork-phone.png` | Closing bell takes 22 or 24 beats by opener. Copper defeats all 20 legal replies to B6. |
| `python3 probe.py` | Terminal output only | Touch answers Printworks on pair B at beat 16. Retrying the occupied line on A leaves the beat at 16. |

Each command can run independently after setup. Run the first three to regenerate all six screenshots. The probe is optional for image regeneration and checks the reported input collision. `python3 full.py` runs both full-play groups in one invocation. The retained PNGs and scripts are under each project's `docs/reviews/visual-final-evidence/`. The P09 directory contains all three scripts. Font rendering and short-lived touch feedback may change pixels between systems.
