# 发布前可携带性抽检

对 P01–P16 的 V3 快照各做一次独立目录试跑。每个项目单独复制到临时目录的 `portable folder` 下，工作目录为项目根，临时副本不含仓库的其他项目。命令使用本机已装依赖和随附样例，产生的文件写到副本。环境为 Linux x86_64、CPython 3.12.14、Node 24.22.3、NumPy 2.3.5、SciPy 1.17.0、Pillow 13.0.0。P05 的独立号码核对还调用系统 libzbar。Python 命令均用 `python3 -B`，运行时设置 `OPENBLAS_NUM_THREADS=1`。

下表命令按实际运行顺序排列。退出码的数组位置与命令位置相同。完整 V3 提交与目录树见 [版本记录](versions.json)。可在仓库执行 `git archive <V3 提交> -- <项目目录>`，将输出解包至任意含空格路径，在该项目目录重跑。

| 槽位与 V3 提交 | 实际命令 | 预期退出 | 实际退出 | 观察 |
| --- | --- | --- | --- | --- |
| P01 `2790c69df309` | `python3 -B slewbound.py examples/dropout.csv --floor 0 --ceiling 1 --slew 1` | 0 | 0 | 用随附漏采样例运行核心 CLI。 |
| P02 `947511109cf3` | `python3 -B lexicon.py build examples/terms.txt demo.lxr --interval 3`<br>`python3 -B lexicon.py get demo.lxr archive/telescope/A002 望远镜/目镜 archive/telescope/A004`<br>`python3 -B extended.py` | 0, 0, 0 | 0, 0, 0 | 词库构建后重开查询；扩展实验读取随附时区快照。 |
| P03 `78e55c17e387` | `python3 -B mesh.py check`<br>`python3 -B mesh.py demo --save-orders --out my-demo` | 0, 0 | 0, 0 | 结构检查和含排列输出的演示均完成。 |
| P04 `54feda50fd60` | `python3 -B probe.py`<br>`python3 -B check.py`<br>`python3 -B study.py study run`<br>`python3 -B recovery.py replay-recovery` | 0, 0, 0, 0 | 0, 0, 0, 0 | 手算探查、契约检查、实验重算及翻相清欠分析均完成。 |
| P05 `66d47896410d` | `python3 -B stripecheck.py samples/proof.png`<br>`python3 -B stripecheck.py samples/scuff.png --rows 42,87,99 --json report.json`<br>`python3 -B tools/oracle.py samples/proof.png`<br>`python3 -B stripecheck.py samples/offcenter.png --rows 150,174,200 --json offcenter-report.json` | 0, 1, 0, 1 | 0, 1, 0, 1 | 两个含污损的样例都生成可读 JSON 并按约定返回 1。ZBar 对完好样稿读出 `4006381333931`。 |
| P06 `a96aa8e75184` | `python3 -B ledger.py show examples/usbc-150.json`<br>`python3 -B evidence/probe.py` | 0, 0 | 0, 0 | 教学记分账本可重开，探查脚本可独立运行。 |
| P07 `5b62d4e42b4a` | `python3 -B style_descent.py list examples/field-before.odt`<br>`python3 -B style_descent.py diff examples/field-before.odt examples/field-after.odt 2` | 0, 0 | 0, 0 | 列出随附 ODT 的段落，比较两份样例的同一段落。 |
| P08 `2da0051153d2` | `python3 -B examples/demo.py`<br>`python3 -B examples/renamed.py` | 0, 0 | 0, 0 | 运行基本迁移和重复录音改名的复核脚本。 |
| P09 `8ae04934a0bc` | `node tests/probe.mjs`<br>`node tests/strategy.mjs` | 0, 0 | 0, 0 | 规则探查和策略核对通过。解析 `index.html`，确认其本地入口资源均存在；界面操作见本槽独立浏览器记录。 |
| P10 `56b6dd6cc448` | `python3 -B parlor.py --study cla`<br>`python3 -B parlor.py --replay examples/evening.json` | 0, 0 | 0, 0 | 词缀研究模式可运行，随附对局可重放。 |
| P11 `8d4f25592a19` | `python3 -B render.py --score score.json --out my-performance` | 0 | 0 | 随附谱可重演。发行歌单的三条 WAV 均可用标准库读取，时长分别为 15、17、16 秒。 |
| P12 `c05508111d79` | `python3 -B folio.py recipes/01-perihelion.json out/first.png`<br>`python3 -B folio.py recipes/02-suture.json out/cycle.webp --width 460 --frames 48 --fps 12` | 0, 0 | 0, 0 | 静态 PNG 和 WebP 命令均完成。用 Pillow 打开随附 `editions/02-suture.webp`，读取到 48 帧。 |
| P13 `c6e7f0752eb6` | `python3 -B demo.py` | 0 | 0 | 排班演示在项目副本中完成。 |
| P14 `e8d36f2f9b4f` | `python3 -B run.py examples/branches.json`<br>`python3 -B run.py examples/branches.json --seed '[0,1]'` | 0, 0 | 0, 0 | 默认种子和显式向量种子均通过正常入口运行。 |
| P15 `1c1fabad6039` | `python3 -B shoot.py check demo`<br>`python3 -B shoot.py render demo take-01` | 0, 0 | 0, 0 | 内置镜头通过检查及渲染。用 Pillow 打开随附 APNG `evidence/tide-signal.png`，读取到 32 帧。 |
| P16 `a8e66a99d536` | `python3 -B scoreline.py run --data data/matches.csv --cutoff 2023-08-01 --out my-run`<br>`python3 -B scoreline.py predict --model my-run/model.json --date 2023-08-11 --home 'Burnley FC' --away 'Manchester City FC' --grid 6 --out fixture.json`<br>`python3 -B scoreline.py record --input fixture.json --home-goals 0 --away-goals 3 --out result.json` | 0, 0, 0 | 0, 0, 0 | 按 README 顺序重算、读取生成的模型、预测并写入赛果回执。 |

逐个重算 389 个项目文件的 Git blob，与对应 V3 提交一致。抽检 227 处项目内 Markdown 相对链接。项目目录单独携带时，P13 的历史轮次说明原有一处仓库级评审链接不可用，试跑所用入口和资产均可携带。P05 在临时目录使用原项目下的 `evidence/v3-decoder.patch` 重定向输入，逆用命令成功。
