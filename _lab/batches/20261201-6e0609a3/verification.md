# 20261201-6e0609a3 独立批次启动与演示复验

执行者为 /root/batch_smoke。使用 git archive 将冻结源码解至临时目录，在各项目自己的目录中执行下列命令。以 dd0e6554692e539888aa06bd97d48eb6eda37068 为基准，P14 更新到 ce603557a53e4326074fbc73e020cdadbaf5c0d6，P12 更新到 c168c9187e699857920f0f90596d25e5c76ff522。运行环境为 Linux、Python 3.12.14、无头 Chromium 156.0.8078.79。两个浏览器项目使用真实浏览器的键盘与触屏仿真。生成文件写入临时副本。

## 汇总

在提交 c168c9187e699857920f0f90596d25e5c76ff522 下核对了 16 个 project.json，在 Git 树内定位演示、评审及证据文件，并解析项目 README 中指向本地文件或目录的 Markdown 链接。16 个指定演示全部存在。项目内去重后共有 214 个 README 本地链接目标及 72 个元数据演示、评审和证据目标，两类计数可重叠。

14 个非游戏项目共执行 157 个 unittest 测试，全部通过。P09、P10 另行通过 Node 脚本与浏览器套件，各自完成全五关并验证手机交互。P01 运行默认实验及小规模噪声扫描，P02 重做 216,000 份抽样，P04 复查随附 86,400 项区间结果，P13 重跑小规模配对穷举，P15 重做 SQLite 对照，P16 重跑两个策略、四档预算对照。P12 仅复验数字纸样，未实体打印或装配。

P12 的初次复验复现了说明书十瓣 Letter 案例在第二页越过可打印边距的问题。冻结 V4 后重新生成，验证通过，3 张分片中 4,033 个数字拼装采样点全部保留。P09/P10 的首次浏览器尝试受沙箱本地套接字限制，随后启用本地服务所需的网络权限重新运行，两套均通过。

## P01 · gap-atlas

演示文件为 `evidence/effects.png`。 10 项 unittest 通过。默认基准、CSV 填充、16 次配对试验的噪声扫描。

```sh
python3 gap_atlas.py fill examples/input.csv result.csv
python gap_atlas.py fill examples/input.csv filled-out.csv
python gap_atlas.py bench --out run/bench
python gap_atlas.py noise-sweep --trials 16 --bootstrap 100 --out run/noise
python -m unittest discover -s tests -v
```

## P02 · gini-lens

演示文件为 `evidence/canonical/bias-atlas.png`。 7 项 unittest 通过。固定种子、每单元 12,000 次，共 216,000 个样本，生成图表。

```sh
python study.py sample 0 0 0 3
python study.py run --seed 20261201 --repeats 12000 --out results
python render.py results
python -m unittest -v test_core
python3 study.py sample 0 1 2 4
```

## P03 · crossing-curve

演示文件为 `evidence/crossing.png`。 13 项 unittest 通过。读取原始实验并穷举 4×4 网格。

```sh
python3 crossing.py analyze evidence/raw.json
python crossing.py analyze evidence/raw.json
python crossing.py exact --side 4 --out my-exact.json
python -m unittest -v
```

## P04 · block-season

演示文件为 `evidence/coverage.png`。 13 项 unittest 通过。144 组、86,400 项区间、24 项配对比较。

```sh
python3 block_season.py fixtures/edge.csv --method moving --length 2
python block_season.py fixtures/edge.csv --method moving --length 2 --draws 1999 --seed 1845
python audit.py evidence/default
python -m unittest discover -s tests -v
```

## P05 · keybed-map

演示文件为 `evidence/v1-audit.txt`。 11 项 unittest 通过。覆盖审计和 D4 键按下查询。

```sh
python3 keybed.py audit examples/forge-bells.sfz --keys C4..B5
python keybed.py audit examples/forge-bells.sfz --keys C4..B5
python keybed.py probe examples/forge-bells.sfz D4 72
python -m unittest discover -s tests -v
```

## P06 · hdu-ledger

演示文件为 `docs/v1.md`。 13 项 unittest 通过。样例文件审计与参考实现回读。

```sh
python3 hdu_ledger.py examples/night.fits
python hdu_ledger.py examples/night.fits
python examples/demo.py
python tests/reference.py examples/night.fits
python -m unittest discover -s tests -v
```

## P07 · ogg-stitch

演示文件为 `evidence/intact.txt`。 10 项 unittest 通过。检查交错 Ogg，提取跨页包并核对 510 个字节。

```sh
python3 ogg_stitch.py inspect examples/interleaved.ogg
python ogg_stitch.py inspect examples/interleaved.ogg
python ogg_stitch.py extract examples/interleaved.ogg 0/17/2 -o packet.bin
python -c "from pathlib import Path; assert Path('packet.bin').read_bytes()==b'Z'*255+b'Q'*255"
python tests/verify.py
```

## P08 · traverse-book

演示文件为 `demo/willis-report/legs.csv`。 10 项 unittest 通过。重新平差，验证新报告及随附 Willis 报告。

```sh
python3 traverse.py verify demo/willis-report
python traverse.py adjust examples/willis-control.json examples/willis.csv --out report/willis
python traverse.py verify report/willis
python traverse.py verify demo/willis-report
python -m unittest discover -s tests -v
```

## P09 · halfturn-courier

演示文件为 `Halfturn-Courier.zip`。双覆盖对照 6,120 次，五关最短长度 4/8/14/31/56。浏览器覆盖键盘、触屏、五关通关、回放、撤销、八种存档和刷新。打包后与提交内的 ZIP 逐字节相同。

从 Git 导出随附 ZIP，解压出唯一 HTML，按双击打开所用的 file 协议另行尝试。该浏览器返回 ERR_BLOCKED_BY_ADMINISTRATOR。独立复验中，源码页面及包内页面均通过本机 HTTP 提供并完成桌面、手机测试。

```sh
node tests/probe.cjs
node tests/invariants.cjs
python build.py
python tests/browser.py --output qa/browser
python tests/browser.py --bundle --output qa/bundle
python tests/browser.py --url file:///tmp/6e-batch-qa/shipped-offline/Halfturn-Courier.html --output qa/file-offline  # Chromium 管理策略阻止 file 协议，退出码 1
```

## P10 · cushion-run

演示文件为 `index.html`。物理、回放和五关解路通过；另验桌面拖拽、导入导出、坏杆谱、触屏出杆和移动端布局。

```sh
python -m http.server 23741 --bind 127.0.0.1  # 独立进程，以下浏览器命令完成后关闭
node tests/physics.mjs
node tests/campaign.mjs
node tests/timeline.mjs
python tests/inspection.py http://127.0.0.1:23741
python tests/browser.py http://127.0.0.1:23741
```

## P11 · kerf-tree

演示文件为 `demo/cabinet.pdf`。 15 项 unittest 通过。重新求解并验证 cabinet，生成打印 HTML，导出并验证 nestbox 工序。仅数字工艺验证。

```sh
python kerf.py plan demo/cabinet.json -o cabinet.plan.json
python kerf.py verify demo/cabinet.json cabinet.plan.json
python kerf.py print demo/cabinet.json cabinet.plan.json -o cabinet.html
python kerf.py bench demo/nestbox.json demo/nestbox.plan.json --format json -o nestbox.tape.json
python kerf.py audit demo/nestbox.json nestbox.tape.json
python -m unittest -v
python3 kerf.py verify demo/cabinet.json demo/cabinet.plan.json
```

## P12 · lantern-gores

演示文件为 `demo/300mm-a4/pattern.pdf`。 7 项 unittest 通过。复验 README 的 Letter 输入；三张裁片零丢失，同时校验两份随附 PDF。

```sh
python3 verify.py demo/300mm-a4
python lantern.py --diameter 360 --gores 10 --tab 7 --paper Letter --margin 12 --overlap 14 --out my-lantern-v4
python verify.py my-lantern-v4
python assemble.py my-lantern-v4 --preview assembled-v4.png
python -m unittest -v test_lantern test_assembly
python verify.py demo/300mm-a4
python verify.py demo/360mm-letter
python assemble.py demo/360mm-letter --preview shipped-letter-v4.png
```

## P13 · partner-witness

演示文件为 `examples/holes-atlas.json`。 10 项 unittest 通过。完整穷举三对的 46,656 份偏好及 419,904 条候选边，另抽查 n=4…7。

```sh
python3 partner_witness.py map examples/holes.json
python partner_witness.py map examples/holes.json -o atlas.json
python partner_witness.py verify examples/holes.json atlas.json
python partner_witness.py pair examples/contested.json D w -o rejection.json
python partner_witness.py verify examples/contested.json rejection.json
python -m unittest discover -s tests -v
python oracle_sweep.py
```

## P14 · footfall-press

演示文件为 `examples/lock.md`。 13 项 unittest 通过。渲染、编辑、全流程校验，含 V3 格律诊断以及修正底稿后重新组诗。

```sh
python3 press.py inspect examples/lock.json
python press.py inspect examples/lock.json
python press.py compose examples/lock.json --seed sill-12 --count 3 --out edition.json
python press.py verify examples/lock.json edition.json
python press.py render examples/lock.json edition.json --out chapbook.md
python -m unittest discover -s tests -v
python press.py diagnose examples/broken-meter.json --line 1 --apply 1 --out repaired.json
python press.py compose repaired.json --seed bell --count 1 --out repaired-edition.json
python press.py verify repaired.json repaired-edition.json
```

## P15 · bucket-join

演示文件为 `evidence/demo.txt`。 12 项 unittest 通过。从 C++ 源码编译，运行两类演示，SQLite 独立计数 3,607,403 对。

```sh
make demo
make test
sh examples/hot.sh
python3 examples/count_compare.py .build/bucketjoin
```

## P16 · spillway-ir

演示文件为 `evidence/pressure-trace.txt`。 13 项 unittest 通过。250 个生成块、1,000 份验证机器码、3,000 次差分执行；另对比两种策略生成的 2,000 份机器码与 6,000 次执行。

```sh
python spillway.py demo examples/pressure.ssa -k 3 --args 101 -41 23 --timeline --trace
python spillway.py compile examples/pressure.ssa -k 3 -o pressure-qa.json
python spillway.py run pressure-qa.json --args -6 12 4 --timeline
python -m unittest -v
python fuzz.py --seed 162026 --count 250
python compare_policies.py
python3 spillway.py run examples/pressure.json --args 101 -41 23 --timeline --trace
```

本批次运行记录和输出保存在 /tmp/6e-batch-qa/log，附加的技术对照结果保存在 /tmp/6e-batch-qa/supp/log。
