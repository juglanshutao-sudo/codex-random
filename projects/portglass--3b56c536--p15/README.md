# Portglass

A solo deduction game with a concealed mirror box. Fire a ray from a numbered port, observe its exit, then turn the lettered sockets to match the evidence. A puzzle setter can also load an ASCII chamber into the command-line game and check whether its target can be uniquely determined.

![First light after two probes, with a suggested third experiment](evidence/desktop.png)

## Play

From this directory, start a local server and visit the address it prints at port 8040. The game uses plain HTML, CSS and JavaScript. All game files are local.

```sh
python3 -m http.server 8040 --bind 127.0.0.1
# http://127.0.0.1:8040/
```

1. Select a perimeter port. The two highlighted numbers and the probe log give its entry and exit. A ray travels straight through an empty cell and turns 90° at a diagonal. For example, a rightward ray hitting / turns upward.
2. Select a lettered socket to cycle through slash, backslash and unset. A mirror without a letter is fixed. You can make notes on the board as you go. “Suggest a port” highlights an informative experiment and gives its worst possible survivor count.
3. When a single boundary behavior remains, fill every socket and select **Test layout**. A conflicting guess names a recorded reading it fails. The three campaign targets each determine one layout. The bonus chamber accepts all five layouts with its observed behavior.
4. Advance to the next chamber or revisit a plate through the selector. Probe history and mirror settings are saved in this browser for each chamber. Restarting asks before clearing a plate. Selecting a port or socket also works with Tab and Enter or Space.

**中文速玩**　在项目目录执行上面的命令，在浏览器打开本地地址。点击边缘编号发射光线，记录另一端的编号。点击字母格切换镜面方向。所有剩余方案的边缘响应相同时，填好镜面后点 **Test layout**。奖励关接受所有光学上等价的摆法。

## Command line and reproduction

```sh
node cli.cjs --help
node cli.cjs 1
node cli.cjs 1 < evidence/first-light.commands
node cli.cjs 4 < evidence/vanishing-point.commands
node cli.cjs --file evidence/one-mirror.json
python3 -B scripts/verify.py
```

The command line shares the browser engine. Type `board`, `probe 1`, `hint`, `guess /\/`, `next` or `quit`. Enter guesses literally on stdin. [Replay of a unique solution](evidence/first-light.txt) · [Replay of an equivalent solution](evidence/vanishing-point.txt)

A custom JSON file uses `rows`, an array of equal-length ASCII strings, `answer`, a sequence of diagonals in reading order, `mode`, either `exact` or `equivalent`, and an optional `name`. Use `.` for empty, `?` for an unknown socket, or a fixed diagonal. In JSON a literal backslash is written as `\\`. Boards are up to 12 × 12 with 1–12 sockets. An exact-mode target with several optically identical layouts receives an ambiguity diagnosis and cannot earn an exact solve. Source files contain the authored answers, so this is an offline honor-system game.

## Method and evidence

Ports run clockwise, beginning at the upper-left cell's north face. The solver enumerates every assignment of two diagonals per socket. Each ray tracks cell and direction. A repeated interior state signals a cycle. Boundary rays on this lossless model always have a reverse partner. The graph oracle independently joins the four faces per tile into pairs and reads the two exterior faces in each connected component.

For each remaining port, group all surviving **layouts** by exit. The largest group is the worst outcome. Recommend the smallest worst outcome, breaking ties by ascending port number. Ignore constant-response ports and record each bidirectional pair once. Physically distinct but optically equivalent layouts each retain their own weight. Hints receive only the survivor list. This is a one-probe objective. A minimum-length adaptive solution tree is a different optimization.

| Plate | Sockets | Assignments | Different full port maps | Authored proof, probes with hints |
|---|---:|---:|---:|---:|
| First light | 3 | 8 | 8 | 3 |
| Folded passage | 5 | 32 | 32 | 5 |
| Double refraction | 8 | 256 | 192 | 6 |
| Vanishing point | 4 | 16 | 12 | 3 |

The third plate includes some ambiguous assignments, but its chosen target is unique. Rank checks cover every assignment after each possible single observation and along both tested adaptive policies. The first-informative policy picks the smallest port number that still splits candidates. Both policies stop at one observable class and use identical targets. Across the 256 assignments in Double refraction, minimax averages 4.188 probes and first-informative 4.781. The other three boards show identical means across policies. The exhaustive sample here concerns these boards only.

[Raw V0 optical probe](evidence/v0.json) · [Per-assignment rankings experiment](evidence/trials.json) · [Iteration record](ITERATIONS.md) · [Visual design](DESIGN.md) · [Phone screenshot](evidence/mobile.png)

The trial artifact stores each layout, its complete zero-based exit array, and two query histories. Triples in histories use one-based input and output ports followed by the number of layouts left. Rebuild from the project directory with `node scripts/audit.cjs > evidence/trials.json`. The Python verification also reproduces both CLI samples and checks malformed input. No seed is needed.

**Tested environment** — Node 24.22.3 and Python 3.12.14 with their standard libraries. The browser interaction check uses Chromium 156.0.8078.79 and Python Playwright 1.62.0. With Chromium on PATH and that runner installed, use `python3 scripts/browser.py` to start a loopback server, play both outcomes, check persistence, exercise keyboard and touch input, and regenerate both screenshots. Set the CHROMIUM environment variable to use another Chromium executable. The game has no package installation or hosted service dependency. Local storage is per origin. Testing covered Chromium on Linux.

## References and authorship

- Simon Tatham's collection credits Eric Solomon with Black Box and James Harvey with the puzzle implementation. Its rules show how boundary observations can leave ball positions ambiguous and how an equivalent layout can pass. Portglass applies that test to discrete mirror orientations and reports the size of the equivalence class on the bonus plate. [Black Box rules](https://www.chiark.greenend.org.uk/~sgtatham/puzzles/doc/blackbox.html)
- ThinkFun's published solo game includes 60 challenge cards, mirrors, beam splitters and a checkpoint. It provides a concrete precedent for progressively harder optical puzzles. Portglass uses three original deduction plates, with the worst-case value of each available experiment calculated from the evidence. [ThinkFun Laser Maze](https://www.ravensburger.us/en-US/pdp/44001014)
- Pyrosphere describes dragging laser-interacting blocks to reach targets. Its hint moves a block to a correct position. Portglass asks the player to design measurements, and a hint reveals a port and a bound while leaving each mirror orientation open. [Lazors](https://store.steampowered.com/app/341290/Lazors/)

These existing releases establish an audience for solo optics and deduction games. This project has no player study. The chambers, engine, line icon, CSS and capture files are original. The reference products retain their respective rights. No source code, level data, fonts or images were imported from them. Playwright (Apache-2.0) and Chromium (BSD-style with separately licensed components) were used as external test tools. The visual design used the Codex Designer native workflow and its design methodology, consulted 2026-12-01. The project carries the [MIT license](LICENSE).

## Follow your own ray

After recording a pair and setting every lettered socket, select **Trace** beside a reading. The dashed path shows how the mirrors you entered would steer that ray. The text lists every visited cell in order and compares your predicted exit with the recorded exit. Changing a mirror clears the overlay. In the terminal use `trace PORT DIAGONALS` after probing that port. [Example on a conflicting layout](evidence/hypothesis.png)
