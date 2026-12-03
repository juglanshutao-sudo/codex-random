# P02 孔数反推 · 独立复现与反例初评

评审 C `/root/research_reproduction`，向 `/root` 回报。批次 `20261202-05fda3b412`，无 Dot。未参与候选设计和开发。冻结提交 `ab7789a1f28111e1e0def91bc3c8317ae03723af`，取自 `05f-freeze-ab7789a1f2/hole-census--05fda3--p02`。在私有 `/tmp/05frepro.Ta00IY` 副本、Linux 6.18.64 x86_64、CPython 3.12.14 运行。

**结论**　合法轮廓的三项计量和孔数通过预定重放与 96 个独立变换检查。纯数字入口接受了在声明拓扑下仅凭边界数就能排除的输入。

## 冻结实验重放

阅读 README、DESIGN、证据索引、`census.py`、`experiment.py`、作者测试，查看示例坐标与 28 行结果。目标是独立获得 A、B、I，比较广义 Pick 公式和总猜无孔基线。运行以下命令，另核对了附录中的 `counts 36 40 17` 条件结果。

```sh
python -B docs/evidence/v0_probe.py
python -B census.py shape examples/annulus.json --map
python -B census.py counts 36 40 17
python -B experiment.py > "$OUT/observations.csv" 2> "$OUT/experiment.log"
python -B -m unittest -v
```

V0 菱形 25/25 个点与手工表一致。28 个观测按孔数 0、1、2 分为 12、12、4 条，三数公式各组全中，基线共 12/28。八项非法拓扑均按预登记原因拒收。方孔 CLI 返回面积 32、边界 32、严格内部 16、孔数 1。实验表、剔除记录、探针输出与冻结版逐字节相同，10 项作者测试通过。[逐文件散列和测试输出](evidence/P02-replay.txt)

## 新评估

运行 `python -B evidence/P02-check.py "$PROJECT"`。独立构造 24 个矩形材料和 0 至 3 个分离矩形孔，以矩形乘积直接确定净面积，周长确定 B，以 `(W−1)(H−1)−Σ(w+1)(h+1)` 求 I。再做四种整数可逆变换，含剪切和反射，随机打乱环序和方向。这些变换保持面积与格点一一对应。`measure` 的 96/96 套 A、B、I、h 均正确。[脚本](evidence/P02-check.py) · [输出](evidence/P02-check.txt)

**C-P02-1，中等，待项目负责人修正、C 复验。** `census.py:100` 的 `infer` 检查面积、边界下界和 h 的整性，却未检查孔数所要求的最少边界点。`python -B census.py counts 199/2 3 0` 以状态 0 给出 `conditional_holes=99`。100 条互不接触的简单整格环至少需要 300 个边界格点。单凭 B=3 就已排除这个条件解。`geometry=unchecked` 对分量数未知等歧义很有帮助，但没有解释当前三项观测与声明前提直接矛盾。建议检查 `B ≥ 3(h+1)`，用清晰诊断和退出状态 2 报与此前提冲突的输入，继续把满足必要条件的输入明确记为条件结果。复验应保留合法最小三角形和已有分离分量歧义示例。
