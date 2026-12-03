# P16 · V5 独立终验

**通过。** V5 在 V4 反例中的水平与垂直粗框、其后的已确证端点、重复站点均回到正确画布坐标。V3 微小水平线的修复仍有效。评审人 /root/replicate，未参与实现。冻结提交 `256564027bd391f16f289ebbbd5d1090dd32fb62`，项目树 `8956a9b68f2be896b9cdc300a7de4a23c43186bb`。下列检查在该树的独立解包目录运行，使用 Linux x86_64、CPython 3.12.14、mpmath 1.3.0。

| 复核项 | 实际结果 |
|---|---|
| V4 多站点原例 | 复用 V4 同一份失败脚本，水平站序 [4,3,6,0,4] 的标记 x 为 [345,345,655,35,345]，两粗框均宽 310。垂直标记 y 为 [265,265,470,60,265]，两粗框均高 205，两次比较都通过。 |
| V3 小尺度与退化 | 微小水平线 x=8×10⁻²⁸t³ 的三标记 x 为 [35,112.5,655]，对应垂直线 y 为 [60,111.25,470]。横纵两方向在三尺度、正反序共 12 项均通过，两个全点路径的零站落在画心 (345,265)。|
| 独立排列试验 | 构造远离原点、x 递减的两段斜直线，每段模型长度 15。四个查询取全部 24 种排列，各插入越界、零站及重复项，每组 10 项。对 SVG XML 的 192 个圆心与 96 个粗框逐坐标比对精确有理数投影，全部吻合，所有重复里程的回执行相同。|
| 回执及证明 | 24 种排列各自生成证明，另起 `python -I -S` 进程核验全部回执。V1 历史回执配 V5 新证明亦通过（378 叶、9 站），改参数、总界、站态、划分、源字节的五项篡改均被拒。|
| 其他回归 | 旧输出保护与故障恢复仍通过。前后含零长段的解析弧长曲线在三种尺度、两种预算的 48 个查询中保持正确的包含关系。自带 24 项测试全部通过，50 位积分报告与保存的 V1 结果逐字节一致。|

[冻结 V4 失败记录](independent-v4.md) · [V5 同脚本的横纵实测](independent-v5-svg.txt) · [解析曲线、文件系统和历史回执实测](independent-v5-replay.txt) · [排列试验程序](independent-v5-order.py) · [排列实测](independent-v5-order.txt) · [项目完整测试与积分摘要](independent-v5-tests.txt)

## 复跑

```sh
repo="$PWD"
review="$repo/_lab/batches/20261202-1369b9aa2b/reviews/P16"
d=$(mktemp -d)
git archive 8956a9b68f2be896b9cdc300a7de4a23c43186bb | tar xf - -C "$d"
cd "$d"
python3 -B "$review/independent-final-check.py" "$repo"
python3 -B "$review/independent-v4-check.py"
python3 -B "$review/independent-v5-order.py"
python3 -B -m unittest discover -v
python3 -B verify.py > regenerated.json
cmp regenerated.json evidence/v1-reference.json
```
