# P02 独立复现与反例

批次 `20261202-2ead8e54c8`，项目 `hinge-rank--2ead--p02`。2026-12-03，评审任务 `/root/research_repro`，Linux CPython 3.12.14。评审者独立执行项目入口和对照，仅维护本审查记录。

## 初审文件 SHA-256

- `hinge.py` — `851dd5c142262a18c852d3eb263fb1ca5b6ea91607ec173eb8d2a8ae44233633`
- `rigidity.py` — `d0bf3c5d7bd7f745191598b41b897609c12a6ad3b99b9450387ea7516656aff3`
- `verify_braces.py` — `1f27ab2073c3025e92ec66b99927f89cbbd6221943953502ab569cde0eccb787`
- `study.py` — `93bc712713d61586f4251d98295c91d7c44e0165e36418c2a40bb5af69ba7cb0`
- `brace_study.py` — `aa24b54cba26ef011fc96482904f87535d3b246cc07cb031209a1a602a7f5425`

## 原版复现

```sh
out=$(mktemp -d)
python3 -B study.py > "$out/study.json"
cmp evidence/study.json "$out/study.json"
python3 -B brace_study.py > "$out/brace-study.json"
cmp evidence/brace-study.json "$out/brace-study.json"
python3 -B hinge.py examples/leaf.json --brace C E --json > "$out/leaf.json"
python3 -B verify_braces.py "$out/leaf.json"
python3 -B -m unittest -v
```

两份研究数据逐字节一致。叶点样例的原始和加撑状态合计通过五份证书，原版 7 项测试通过。

## 合法坐标导出和重开

在临时目录执行下列 Python 代码可复建独立构形。各坐标的分子和分母原始长度均为 319 位，处于说明书允许范围内。九个顶点、十五根杆与一根候选均合法。

```python
import json
import random
from pathlib import Path

rng = random.Random(903)
edges = "AC AD AG AI BE BF BH CE CF CG CH CI DF DI EG".split()
def component():
    return f"{rng.randrange(10**318,10**319)}/{rng.randrange(10**318,10**319)}"
points = {v: [component(), component()] for v in "ABCDEFGHI"}
model = {"vertices": points, "bars": list(map(list, edges)), "candidates": [["F", "H"]]}
Path("circuit.json").write_text(json.dumps(model))
```

原版项目入口 `python3 -B hinge.py circuit.json --json` 退出 2，提示整数转十进制字符串超过 4,300 位，未输出报告。作为定位对照，在仅该进程中设置 `PYTHONINTMAXSTRDIGITS=0` 后，同一输入输出 227,501 字节报告，坐标秩 15、候选增量 0。最长线性组合权重的分量含符号长 10,819 字符。默认环境的 `python3 -B verify_braces.py report.json` 又因一项 10,816 位数的转换而退出 2。对照环境中同一报告的证书核验通过。已向 P02 负责人提交，需同时复验默认环境下的输出和读回。

## 修正后独立复验

- `hinge.py` — `39923b6f3c630f3c24da32c6c5c6aa0d2c0603fc4091ea24c93a2619133e5f3e`
- `verify_braces.py` — `f357bfbacbc119c5a634d74bda982808032484462a0a957a49c8894c302addd1`
- `rigidity.py` — `d0bf3c5d7bd7f745191598b41b897609c12a6ad3b99b9450387ea7516656aff3`

在默认 CPython 设置下重新生成上面的九点报告。原反例现退出 0，227,501 字节输出与修正前放开解释器数字位数的对照逐字节相等。默认核验器也成功读回并验证一份证明。单独将第一项线性组合系数的分子乘以 10 后，核验器退出 2，明确报告 F–H 的组合错误。

七项单元测试全部通过。重新运行研究脚本，两个研究 JSON 与公开数据逐字节相同。这里核验的修正覆盖合法坐标生成的长系数输出、读回及篡改检出。复现与反例责任通过。
