# 冻结源码的独立工作区复跑

从 Git 对象逐一导出 16 个项目到新的工作目录，保留二进制数据与文件模式。在每个项目内实际运行下列命令；四个界面项目使用本机 HTTP 和 Chromium。P15 追加导出其最终冻结版本；P07 和 P12 在 V4 修正后重新导出并运行。每行列出实际运行快照的提交和完整输出。

环境为 Linux、Python 3.12.14、Node 24.22.3、Chromium 156.0.8078.79、NumPy 2.3.5、SciPy 1.17.0。总计 33 条命令，退出码全部为 0。浏览器内测试含桌面和移动尺寸仿真；各项目的下载、回放或音频操作详见运行输出。

| 项目 | 导出提交 | 命令与原始输出 |
|---|---|---|
| P01 缺一块之后 | `1ba18394a07c` | [`python -B -m unittest -v`](P01-1.txt)<br>[`python -B aftershock.py frontier examples/bridge.json --pair A D`](P01-2.txt) |
| P02 轮换菱形 | `1ba18394a07c` | [`python -B -m unittest -v`](P02-1.txt)<br>[`python -B lab.py swap left 0 1`](P02-2.txt) |
| P03 整线置信带 | `1ba18394a07c` | [`python -B -m unittest -v`](P03-1.txt)<br>[`python -B run.py --n 12 --interval -1 1 --reps 256`](P03-2.txt) |
| P04 随访镜面 | `1ba18394a07c` | [`python -B -m unittest -v`](P04-1.txt)<br>[`python -B mirror.py analyze examples/mixed.csv`](P04-2.txt) |
| P05 前后桩号簿 | `1ba18394a07c` | [`python -B -m unittest discover -s tests -v`](P05-1.txt)<br>[`python -B station.py examples/missouri.json inverse 185+40`](P05-2.txt) |
| P06 Gran 滴定簿 | `1ba18394a07c` | [`python -B -m unittest -v`](P06-1.txt)<br>[`python -B gran.py examples/hansen.json examples/hansen.csv --out smoke-export`](P06-2.txt) |
| P07 卷边拆检簿 | `7e2c175b503f` | [`python -B -m unittest -v`](P07-1.txt)<br>[`python -B seam.py inspect examples/plan.json examples/complete.csv --export smoke-result.zip`](P07-2.txt) |
| P08 净活种称量单 | `1ba18394a07c` | [`python -B -m unittest discover -s tests -v`](P08-1.txt)<br>[`python -B seed_sheet.py examples/paddock.json`](P08-2.txt) |
| P09 回环渡口 | `1ba18394a07c` | [`node tests/rules.mjs`](P09-1.txt)<br>[`node tests/transfer.mjs`](P09-2.txt)<br>[`python -B tests/browser.py`](P09-3.txt) |
| P10 五缕香札 | `1ba18394a07c` | [`node scripts/check.mjs`](P10-1.txt)<br>[`python -B scripts/browser_check.py --out smoke-out`](P10-2.txt) |
| P11 转场的那一侧 | `1ba18394a07c` | [`node tests/model.mjs`](P11-1.txt)<br>[`python -B tests/browser.py`](P11-2.txt) |
| P12 石线随流 | `7e2c175b503f` | [`node tests/geometry.mjs`](P12-1.txt)<br>[`python -B tests/browser.py`](P12-2.txt) |
| P13 新字见证 | `1ba18394a07c` | [`python -B -m unittest -v`](P13-1.txt)<br>[`python -B freshword.py compare examples/left.json examples/right.json`](P13-2.txt) |
| P14 胜区契约 | `1ba18394a07c` | [`python -B test_dominion.py`](P14-1.txt)<br>[`python -B demo.py`](P14-2.txt) |
| P15 循环节拍 | `ce712fdabc84` | [`python -B -m unittest discover -s tests -v`](P15-1.txt)<br>[`python -B tempo.py compare examples/inspection-cell.json acquire 5`](P15-2.txt) |
| P16 上下文秤 | `1ba18394a07c` | [`python -B -m unittest -v`](P16-1.txt)<br>[`python -B weigh.py audit --history 1 --bits 010010 --nodes`](P16-2.txt) |
