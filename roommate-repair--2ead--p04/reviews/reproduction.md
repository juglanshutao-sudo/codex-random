# P04 独立复现与反例

批次 `20261202-2ead8e54c8`，项目 `roommate-repair--2ead--p04`。2026-12-03，评审任务 `/root/research_repro`，Linux CPython 3.12.14。评审者独立执行项目入口和对照，仅维护本审查记录。

## 初审文件 SHA-256

- `repair.py` — `96f07ae2e72b9dd22595e8eb90cd4c80f60dccb2a06cebe4d75907dbe4eff8bc`
- `oracle4.py` — `4e2cc55221d58c6d1fa242b12860b26cae8faa97fa21cdd807184e9aaf539c7c`
- `study.py` — `076d090ab8b3034bdac2a4e785e10aeb25d8df0db3fe875cda0f9d4fd69d2c3c`
- `test_cli.py` — `75d849b9ca7f87a28bf8e5c2eaae4b4cee242cab13803173d8b75a03c34f8f53`

## 完整复现

```sh
out=$(mktemp -d)
python3 -B study.py --out "$out/study"
cmp evidence/four.csv "$out/study/four.csv"
cmp evidence/sizes.csv "$out/study/sizes.csv"
cmp evidence/summary.json "$out/study/summary.json"
python3 -B repair.py solve examples/cycle4.json > "$out/cycle.json"
cmp evidence/cycle4-repair.json "$out/cycle.json"
python3 -B repair.py verify examples/cycle4.json "$out/cycle.json" --optimal
python3 -B repair.py solve examples/shared6.json --matching examples/target6.json > "$out/shared.json"
python3 -B repair.py verify examples/shared6.json "$out/shared.json" --matching examples/target6.json --optimal
python3 -B -m unittest -v
```

两张原始表、一份汇总和四人证书逐字节一致。四人 5,184 项对照无差异，较大规模 288 个样本的分组汇总成功重建。自由四人和指定六人证书分别核验 1 步和 2 步，原版 3 项 CLI 测试通过。

## 独立反例尝试

另写六人广度优先搜索，仅从 `examples/shared6.json` 的原始偏好出发，固定 `examples/target6.json` 的配对。对每个新状态逐行交换相邻两人并去重。逐一检查十五对人中是否存在双方都更喜欢对方的非配偶。首次到达稳定状态的深度为 2。此核对允许原偏好中的任意相邻交换，独立确认指定共享阻挡案例的最短距离。

把四人证书中唯一的交换记作 s，将序列改成 s、撤销 s、s，并把总成本改为 3。偏好最终状态和配对均保持有效。普通核验退出 0 并报告三步，添加 `--optimal` 后退出 2 并报告存在更低成本。复现与反例责任通过。较大规模抽样仅支持所测试的零成本判定和可行性，附加六人最短路核对限于指定案例。

## 八人自由配对的两步下界

将 `examples/cycle4.json` 复制成 A–D 和 E–H 两组，第二组按 A→E、B→F、C→G、D→H 重命名。每行先列出原有三个组内名字，再列出按字母顺序排列的全部四个组外名字。这样得到可直接重建的八人严格偏好表。

独立生成全部 105 种完美配对，按双方的排序逐对检查阻挡。原始偏好和每一行任一相邻交换形成的 48 个不同邻居均无稳定配对。49 张档案共检查 5,145 种档案与配对的组合，故自由修复最少需要两步。主入口 `repair.py solve` 给出两步，在 B 的行交换 C、A，在 F 的行交换 G、E。独立阻挡检查确认修订后存在稳定配对。这给出了一个自由距离确为 2 的实例，补充了原版 288 个抽样中观测到的 0 或 1。

## V3 组内阻挡下界

- `bounds.py` — `c28d3e57ea82a9c0c22b133341e43f15be8c3bb3c9b73f1d6bd3873c562e7824`
- `repair.py` — `96f07ae2e72b9dd22595e8eb90cd4c80f60dccb2a06cebe4d75907dbe4eff8bc`
- `examples/two-cycles.json` — `1b64c4eb49d9f04a9a936037c93e75c33339795f905601dcb78ad11d6bf90a93`

对公开八人输入分别执行 `python3 -B bounds.py examples/two-cycles.json` 和 `python3 -B repair.py solve examples/two-cycles.json`，所得两个 JSON 与仓内保存的证据逐字节相等。指定 `verify --optimal` 后核验通过。把两步证书逐步用于原档，每次将当前档案经标准输入重新交给下界 CLI，三次得到 2、1、0。输出的各阻挡组彼此不相交。上述独立一步邻居穷举已给出原例相同的下界。

另外按每人 3! 种排序枚举全部 1,296 个四人档案，对三种配对直接按原始排名查阻挡。若当前不稳定，再搜索所有一次邻位交换以确认距稳定状态为 1。下界函数对 1,248 个距离为 0 的档案返回 0，对 48 个距离为 1 的档案返回 1。V3 复现与反例责任通过。该全覆盖一致性仅针对四人，其他规模的下界只在匹配的上界可证实时才能确定精确距离。
