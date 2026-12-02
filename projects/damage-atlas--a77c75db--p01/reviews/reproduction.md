# P01 重绘面积实验独立复现

独立评审丙（/root/research_reproduce），2026-12-01 UTC，未参与项目实现。被审提交为 `24d3793c3affd901839f9562e5f8dbc12ca9acc5`。读取工作树 `/workspace/lab-review2`，输出目录为 `/tmp/a77-reprod-p01`。环境为 Linux x86_64、CPython 3.12.14、Matplotlib 3.10.8，绘图后端 Agg。

## 原实验与核对

```sh
cd /workspace/lab-review2/projects/*--p01
d=/tmp/a77-reprod-p01
mkdir -p "$d/mpl"
export PYTHONDONTWRITEBYTECODE=1 MPLCONFIGDIR="$d/mpl" MPLBACKEND=Agg
python -m unittest -v
python oracle.py > "$d/oracle.log"
python experiment.py --out "$d"
python figure.py "$d"
python damage.py examples/four-pixels.json --penalty 24 --frontier > "$d/example.json"
cmp evidence/v0.txt "$d/oracle.log"
for f in conditions.csv frames.json summary.json damage-atlas.png; do cmp "evidence/$f" "$d/$f" || exit 1; done
```

10 个测试通过。独立枚举器给出四点例全部 15 种分区，最优成本 68，贪心成本 79。70 帧共得到 1,400 行策略结果，四个复跑产物及 V0 输出均与提交逐字节一致。另用 CSV 的 frame、penalty 配对 greedy/exact，直接从两种成本算有理数差距，不取汇总字段或超额成本字段。320 个主条件中 7 个达到 5%，最大为 seed-28、λ=12 的 8/43。预注册门槛为 32，故主假设未达到。条件中重复使用了同一批 64 帧。

## 新反例

这是一个有三个相交矩形的局部最优例，输入和完整输出分别在上述目录的 three.json 与 three-result.json。

```sh
cat > "$d/three.json" <<'JSON'
{"frames":[{"id":"three","rects":[[1,2,2,6],[1,4,4,5],[3,3,5,7]]}]}
JSON
python damage.py "$d/three.json" --penalty 3 --frontier > "$d/three-result.json"
```

分别画的面积为 4+3+8，设置费为 9，合计 24。手算仅合并 AB、BC、AC 三种方案的总成本依次为 26、26、29。三框全并的成本为 4×5+3=23。程序报告贪心在 24 停止、精确解为 23，并在 λ=5/2 直接从三框切至一框。这里每一步两两合并都会使成本严格增加。结论可复现，未发现阻断本实验的数值或证据缺陷。
