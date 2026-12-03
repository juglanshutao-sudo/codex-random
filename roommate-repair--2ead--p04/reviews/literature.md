# P04 独立评审 · 研究问题与已有工作

2026-12-03 UTC，独立评审者 `/root/research_lit`，Linux / CPython 3.12.14。对照 P04 立项书、V1 研究证明、求解器与直接 BFS。SHA-256 为 `repair.py 96f07ae2e72b9dd22595e8eb90cd4c80f60dccb2a06cebe4d75907dbe4eff8bc`、`study.py 076d090ab8b3034bdac2a4e785e10aeb25d8df0db3fe875cda0f9d4fd69d2c3c`、`docs/research.md a1b1ad20def8fb51eed156fc65da4d9a1dfa8a0a180b3d474fd9de9614b0f193`。

Irving 给出原始稳定室友的二次时间存在性算法。Glasgow 的程序文档允许不完整名单。Tan 用稳定分划及奇数部分刻画存在性。Chen 与 Schlotter v2 定理 4.2 讨论指定匹配，定理 4.3 讨论通过交换产生稳定或完美稳定匹配，在更一般的可接受名单模型给出复杂性结果。P04 处理严格全排序、偶数人、单位相邻交换，贡献是有限规模可执行求解器、证书和完整四人校验。上述文献不能自动给出严格完整子类的复杂性下界。[Irving](https://doi.org/10.1016/0196-6774(85)90033-1) · [Glasgow 程序说明](https://www.dcs.gla.ac.uk/research/algorithms/stable/software/Roommates_Ada/READ_ME_Roommates.htm) · [Tan](https://doi.org/10.1016/0196-6774(91)90028-W) · [Chen 与 Schlotter §4](https://arxiv.org/html/2502.01215v2)

审阅证明时按任意成功编辑固定其最终配对。每条原始阻挡边需要在至少一端翻转候选人和配偶的相对位置，翻转间隔 d 至少需要 d 次相邻交换。每行把配偶提升到所承担阻挡边的最大距离，同时达到该下界，也令配偶前方集合只缩小。取遍分摊方式与完美配对即可得到全局最小值。权重不同、偏好并列、名单不全均会改变论证的前提。

下列研究命令实际执行，三个文件均逐字节匹配。四人 1,296 个档案各比较四种目标，共 5,184 次无分歧。288 个较大样本中的自由费用只有 0 或 1。各样本另用独立存在性枚举判零，重放非零证书给出可行上界。[四人数据](../evidence/four.csv) · [规模实验](../evidence/sizes.csv)

```sh
python -B study.py --out /tmp/2ead-lit-p04
cmp /tmp/2ead-lit-p04/summary.json evidence/summary.json
cmp /tmp/2ead-lit-p04/four.csv evidence/four.csv
cmp /tmp/2ead-lit-p04/sizes.csv evidence/sizes.csv
```

针对 V1 留下的“自由目标代价大于 1”问题，另由评审者临时构造并通过普通 CLI 求解下例。输出为 2，配对为 A0–B0、A1–B1、C0–D0、C1–D1。

```sh
python -B - <<'PY2'
import json, subprocess
from pathlib import Path
four = json.loads(Path('examples/cycle4.json').read_text())
profile = {}
for s in '01':
    other = '1' if s == '0' else '0'
    for name, row in four.items():
        profile[name+s] = [x+s for x in row] + [x+other for x in four]
result = subprocess.run(['python','-B','repair.py','solve','-'], input=json.dumps(profile),
                        text=True, capture_output=True, check=True)
cert = json.loads(result.stdout)
print(cert['cost'], cert['matching'])
assert cert['cost'] == 2
PY2
```

若只允许一次交换，两组四人中至少一组完全未经改动。这组的对外配对人数必为偶数。若至少两人外配，两人均优先选择任何组内伙伴，彼此阻挡。若全组内配，则原始四人循环无稳定解。故至少两步，逐组各修一步即可达到。这个有构造依据的困难案例可以独立于均匀样本复核。

**结论**　在声明范围内获得支持。固定配对的归约具备一般证明，证书和距离在四人全域通过对照。随机样本中费用的经验分布只适用于这些样本。问题定位、先例归属与研究边界审查通过。
