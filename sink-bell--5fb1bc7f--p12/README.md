# 汇铃谱 · Sink Bell

在一张带汇点的图上，把手中筹码投给指定字母站。每拍流入汇铃的筹码数要对上乐谱，最后还要交出目标存量。开局 A 站只差一枚就会放电。先点 A、再点 B，会连续响两拍；交换顺序，第一拍就会休止。

![四站关第三拍后的实际桌面画面](evidence/v3/desktop.png)

## 开始演奏

只需 Python 3.9 或更新版本与支持原生 dialog 的现代浏览器。游戏、规则、提示、存档均在本机运行。进入本项目目录执行：

```sh
python3 serve.py
```

在浏览器打开 `http://127.0.0.1:8127`。端口被占用时可运行 `python3 serve.py --port 8128`。Ctrl+C 结束。用鼠标、触摸或 Tab 和 Enter 点击图中的站或下方筹码。每站的分数表示“当前数量 / 阈值”，某站的投币配额用尽后，该站仍可接收和发放相邻站的筹码。一次放电沿每条邻边各送一枚，持续到全图稳定。流进 S 的枚数就是这一拍的结果。铃谱偏离后可撤回，或选择重新演奏。右上的曲目选择器可直接打开全部五关；过关后也可点下一曲。

后三关配额多于拍数，留给末拍哪枚筹码会改变结局。求解提示只揭示当前可行下一手及续解数量。第四关演示 Dhar 烧灼层序。第五关“余烬双门”允许两份库存目标，烧灼门决定哪一份能交付。游戏自动保存**当前一局**。切换曲目或重开会替换本机进度；想保留多个分支时，在“存档与回放”导出 JSON。导入后从初局重演每步并校验规则指纹，损坏或过期的文件会报告错误。回放从第 0 帧起，用上、下一帧读每拍投入、输汇、放电轨迹和稳态。存档不含账户信息。

## 离线复现与改关

无浏览器时可用命令行读取、检查或导出同格式的演奏：

```sh
python3 score.py
python3 score.py duet AB
python3 score.py duet B
python3 score.py counter CBD --hint --save my-tape.json
python3 score.py --load my-tape.json
python3 score.py --load examples/counter-three-beats.json --hint
python3 score.py embers EEE --hint
python3 tools/verify.py
```

用 `levels.json` 的副本设计自己的曲目，以 `python3 serve.py --levels my-levels.json` 启动。每关给出 2–8 个 A–H 字母站、S 汇点、无向无重边表、稳定初局与目标局、各站可用筹码、1–9 拍整数目标及烧灼开关。站点数组、坐标、初局、目标和配额按同一顺序。各站必须可达汇点，配额总数介于拍数与 12 之间。比如把第一曲的 `score` 改为 `[0,2]`，保留其余字段，最短解就从 AB 变成 BA。命令 `python3 score.py duet BA --levels my-levels.json` 会重算。新增曲目可用空前缀加 `--hint` 检查是否有解。编排坐标以百分比给出，x 范围 8–92，y 范围 12–84。内置五曲固定，未使用随机生成。

自编曲目可使用单一终盘 `goal`，也可使用 `goals` 写 1–12 个无重复的稳定盘面。两种字段任选一种。完整吻合任一行就满足库存条件，不能跨行逐列选取。设置 `burn_gate: true` 会额外检查该盘面的复发性。可以复制第五曲关闭此开关，比较同一曲的解数变化。变更候选集合会使旧存档规则指纹失配；旧版单终盘曲和原存档继续兼容。

## 证据与设计

- [玩法原型](docs/V0.md) 与 [两种投币次序的实测](evidence/v0.txt)
- [四种界面试案](evidence/directions.png)、[选型理由](docs/design.md) 及 [390 × 844 触摸视口画面](evidence/v3/mobile.png)
- [最短解、策略与顺序无关证明，含剧透](docs/strategy.md) 及 [独立穷举结果](evidence/v3/verification.json)
- [命令行演奏记录](evidence/cli.txt)、[浏览器实操记录](evidence/v3/browser.json) 与 [可导入样局](examples/counter-three-beats.json)
- [第五曲同谱分歧，桌面失手](evidence/v3/gate-loss-desktop.png) 与 [窄屏通关](evidence/v3/gate-win-mobile.png)
- [V2 路径与焦点复测](evidence/v2/after.json)、[V2 可执行快照校验](evidence/v2/SHA256SUMS) 与 [V3 逐条比较](evidence/v3/cli.txt)
- [版本与已知范围](VERSIONS.md)

自检只依赖 Python 标准库。重做界面取证另需 Playwright Python 与 Chromium，可执行 `python3 tools/browser_check.py --out screenshots`；有非默认浏览器路径时追加 `--chromium /path/to/chromium`。脚本自行启动临时回环服务，实际点击、导出文件后重新导入、在桌面及触摸视口截图。概念图再生另需 Pillow 和本机 DejaVu 字体。

## 依据与素材

Sage 的 sandpile 文档区分稳定化、burst 和复发态；本作借其可复算的放电次数和损失指标，将每拍流失转成谜题目标。[Sage Sandpiles](https://doc.sagemath.org/html/en/reference/dynamics/sage/sandpiles/sandpile.html)

Chip-Firing Game 的图除子玩法覆盖不同击发约定。本作限制到稳定面投一枚后仅可过阈发放，汇点只接收。[Chip-Firing Game](https://chipfiring.readthedocs.io/en/latest/)

Corry 与 Perkinson 的教材章节给出无向图烧灼判据，本作在末关显示烧灼层序。已登记的 burning-graph 偏重代数判定；本作对有限投币序列逐拍验收，具有曲目、失败、撤回、策略提示和可转移回放。[Divisors and Sandpiles](https://people.reed.edu/~davidp/divisors_and_sandpiles/mbk_draft.pdf#page=136)

所有关卡、代码、图标、图稿与屏幕图均为本项目原创，授权见 [LICENSE](LICENSE)。字体沿用设备字体，未打包外部字体、音频或图像资源。
