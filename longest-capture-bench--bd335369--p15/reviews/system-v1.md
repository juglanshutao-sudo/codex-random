# P15 · V1 独立系统评审

2026-12-03，评审人 `/root/system_audit`，未参与本作研发。来源为批次 `20261202-bd335369`，冻结提交 `ce00677463e52d3c1cd151089ddd8ec93186ecd5`。在仓库根目录通过下列命令建立隔离目录，以下实测均在其中使用 Linux 和 CPython 3.12.14。

```sh
review_dir=$(mktemp -d)
git archive ce00677463e52d3c1cd151089ddd8ec93186ecd5:longest-capture-bench--bd335369--p15 | tar -x -C "$review_dir"
cd "$review_dir"
```

## 结论

最长吃子、飞王延迟移除、途中抵达升变行、公开实战棋谱重演与预算终止均通过。标准开局中，一条合法平走后误加落点时，拒绝理由把合法的第一段标为出错，影响本作承诺的逐段诊断。

## 实际检查

- 执行 `python3 -B oracle.py` 与 `python3 -B verify.py`。原二维对照器在 2,688 个局部局面及 600 个随机局面上共核对 17,493 条线路。按 FMJD 3.4、4.8、4.11、4.13–4.15 逐项比对可走方向、延迟移除、最大吃子和平局任选以及途中升变条件。[FMJD 国际跳棋规则附件 1](https://www.fmjd.org/docs/Annex_1.pdf)
- 独立取 192 个随机残局（种子 3515）。从 6–45 格中抽取 3–9 枚棋子，保证双方至少各一王；把每局场面旋转 180°，格号换成 51−n，同时交换颜色和行棋方。比较原局与对称局的全盘最大值、全部落点线路及被吃格逐项映射。1,311 条线路均对应。
- 执行 `python3 bench.py judge samples/short.json 32 21 --json`，退出 1，得到更长见证 32×23×12。随后执行 `python3 bench.py judge samples/short.json 32 23 12 --save turn.review --json`；新进程执行 `python3 bench.py replay turn.review --json`、`python3 bench.py list turn.review --json`。三处终局一致，继续可选 27–31 或 27–32。尝试另存到同名文件退出 2。
- 执行 `python3 bench.py replay samples/jansen-wesselink.json --ply 16 --json`，程序验证了 18 手，第 16 手的 19×28×37 吃掉 23、32。编辑副本，把第 18 手改为 [1,1]，只查看第 16 手仍退出 2 且指出 `record ply 18`。

## 首个无效段被错标

```sh
python3 bench.py list samples/initial.json --json
python3 bench.py judge samples/initial.json 31 26 --json
python3 bench.py judge samples/initial.json 31 26 21 --json
```

标准开局全盘最多吃 0，第一条命令的九手合法线路包含 31–26，第二条以 0 退出。第三条正确拒绝整手，却返回 `reason=illegal_hop, step=1`，宣称 31→26 是第一个非法段。32→28 与 32→28→23 亦可复现。原因在 `draughts.py` 的 `adjudicate` 内，长于两格的非法输入会从起点按跳吃逐段解释，忽略已经完整结束的合法平走。

复验应区分“在合法平走后附加落点”与“首段本身走错”，在上述反例中指出多余的第 2 段，保留合法见证、整手拒绝及退出 1。同时回归有吃必吃、短吃、途中停步和真正非法首跃的原因与段号。
