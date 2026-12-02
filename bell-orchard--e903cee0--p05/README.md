# Bell Orchard · 钟铃果园

在六座果园中为三只钟铃排演乐句。每个节拍最多安排一次敲击；每次敲击发出一个直接音，并在稍后的节拍产生另一个音。把敲击与回声组成的音符逐格对齐目标谱，就能开启下一关。重叠音符需要对应的次数，钟铃之间的恢复时间也不同。全程可以静音游玩。

![第一座果园的桌面界面](evidence/v3-desktop.png)

## 启动与操作

在项目目录中运行 `python3 -m http.server 8765 --bind 127.0.0.1`，用现代浏览器打开 http://127.0.0.1:8765/ 。运行时完全使用本地文件，没有包安装、后端、注册或外部字体请求。声卡可选。

1. 点上方悬挂的钟铃，读出直接音与回声（例如 C → G +2）。
2. 点下方 Strike 行的加号安排敲击。同一拍再次放置相同的钟，会清除它。空心圆表示目标，实心圆表示已配对，斜纹表示多余音。
3. Play score 播放当前方案。Sound on 开启 Web Audio 合成。Hint 会精确判断当前敲击是否还能延伸到解，必要时建议移除冲突的敲击。
4. 匹配所有音后点 Next grove。Groves 可随时查看已开启的关卡。本机浏览器保存各关的草稿、已解谱面和音效设置。未授权浏览器存储时，本次会话仍可游玩。

在 Groves 目录的 Wild groves 中输入 1–999999 的种子，或点 Random。相同的种子生成相同的目标谱，范围为 7–10 拍，每谱包含三种钟铃和至少一个同拍重音。游戏分别保存每个种子的草稿。解完后点 Replay this seed 可以从空谱再来一次。

键盘：数字 1–3 选择铃，Tab 定位控件，左右方向键选拍，Enter 放置，Delete 清除，U 撤回当前会话最近的编辑。Esc 关闭指南或关卡目录。

## Mechanism

| Bell | Strike | Echo | Minimum interval between strikes |
| --- | --- | --- | --- |
| Alder | C | G two beats later | 3 beats |
| Birch | E | C one beat later | 2 beats |
| Cedar | C | E two beats later | 2 beats |

A schedule is a list of rests or strikes. Scoring adds both note events to a three-lane integer matrix. Each partial assignment in the hint search finalizes one beat. The search rejects a column if its direct note and the already-scheduled echoes disagree with the target. It also rejects an echo that would overfill a future cell, exceed the board, or violate the bell’s cooldown. Hints first preserve all player strikes. If those constraints are infeasible, they select a solved schedule with the fewest changed cells and identify a conflicting strike.

The campaign grows from 6 to 10 beats. Certain puzzles require a doubled pitch. Drafts and completed arrangements are validated against the same scheduling rules during restoration. Playback traverses the actual score with a visual playhead and optional decaying oscillator partials.

## Check the implementation

```sh
python3 tests/probe.py
node tests/engine.test.mjs
node tests/wild.test.mjs
python3 -m http.server 8755 --bind 127.0.0.1
# In another terminal, with Python Playwright installed:
python3 tests/browser.py http://127.0.0.1:8755/ v3
python3 tests/wild_browser.py http://127.0.0.1:8755/ v3
```

The browser check uses Chromium, defaulting to /usr/bin/chromium. Set the CHROMIUM environment variable for another installation. The runtime requires neither Python Playwright nor Node. The browser test writes desktop, mobile and completed-campaign captures to evidence. [Algorithm results](evidence/v3-algorithm.txt) · [Browser results](evidence/v3-browser.txt) · [Mobile](evidence/v3-mobile.png) · [Completed campaign](evidence/v3-complete.png).

## Replay and measured sound

The Wild groves generator uses a fixed 32-bit pseudorandom sequence to order candidate strikes. Its bounded backtracking constructs a legal schedule and enforces three distinct bells and at least one pair of simultaneous notes of the same pitch. A generated score uses the same independent solver as the campaign. Different seeds can produce identical scores. The 513 tested seeds produced 416 distinct targets. Seed 000412 has a frozen expected score in the test suite. [Seed checks](evidence/v3-seeds.txt) · [Wild grove](evidence/v3-wild.png).

The audio check sampled the actual Chromium Web Audio signal. It measured the direct C on the first beat and delayed G on beat three and checked muted playback for silence. This covers browser synthesis and scheduling. Speaker routing and human listening were outside the headless environment. [Measured signal and seeded UI results](evidence/v3-wild-browser.json).

## Design, sources and scope

The original orchard background is an ImageGen illustration exported as a local WebP. Bell illustrations, logo, layout, score data, synthesis and solver are project-authored. The game uses system serif and sans-serif stacks. External references supplied design and interaction comparisons. No third-party artwork or runtime libraries are embedded.

[Design brief and actual reference studies](docs/design.md) · [Iteration record](docs/iterations.md). Project lead P05 owns this folder in batch 20261201-e903cee0.
