# P16 · V1 独立系统评审

2026-12-03，评审人 `/root/system_audit`，未参与本作研发。来源为批次 `20261202-bd335369`，冻结提交 `ce00677463e52d3c1cd151089ddd8ec93186ecd5`。在仓库根目录通过下列命令建立隔离目录，以下实测均在其中使用 Linux 和 CPython 3.12.14。

```sh
review_dir=$(mktemp -d)
git archive ce00677463e52d3c1cd151089ddd8ec93186ecd5:method-quartet--bd335369--p16 | tar -x -C "$review_dir"
cd "$review_dir"
```

## 结论

V1 达到简报列明的分派、组合及正常/错误调用回放判据。三轴六种优先序均符合独立预测。已验证的使用差距是回放失配信息定位不到事件，接收者无法从错误输出找到一处被改动的值。

## 参照与执行

先核对 HyperSpec 7.6.6.1.2 对首个不同实参特化的优先级规定，以及 7.6.6.2 对 around 委托、before/after 顺序、主方法返回值和缺主方法错误的规定。本审查比较的是项目明确声明的原实参、单继承、单字符串返回子集。环境中未发现 SBCL、CLISP 或 ECL，本次判据为规范原文和手算轨迹。[实参优先序](https://www.lispworks.com/documentation/HyperSpec/Body/07_ffab.htm) · [标准方法组合](https://www.lispworks.com/documentation/HyperSpec/Body/07_ffb.htm)

- 执行 `python3 -B tests/v0_probe.py`、`python3 -B -m unittest discover -s tests -v`，原 11 项测试全过。分别执行 `python3 quartet.py replay evidence/exhibition-call.json --json` 与 `python3 quartet.py replay evidence/no-next-call.json --json`，均退出 0，后者保留原分派结果 `no-next-method`。
- 另建三维 x/y/z。每维采用根 R 和两个兄弟类 L、Sibling，实参均为 L。对每个维度定义一组只在该维特化到 L 的 before/primary/after。每个 primary 委托，然后用本维度名包装下一层结果。通用主方法返回星号，通用 around 用尖括号包装，另设只匹配三个 Sibling 的 around。
- 对六种优先序分别执行 `python3 quartet.py run spec.json --order x y z --record call.json --json`（依次替换排列），各次均由新进程执行 `python3 quartet.py replay call.json --json`。例如 xzy 得到 `<x(z(y(*)))>`，zyx 得到 `<z(y(x(*)))>`。所有 before、primary 按优先序进入，after 按逆序记录；三维都不适用的 around 给出三条逐维淘汰理由。六份回读结果逐项相等。
- 取 `examples/closed-case.json` 的副本移除唯一 primary，保留直接返回的 embargo around。重新运行后，退出 1，错误为 `no-primary-method`，已执行事件数为零。保存并从新进程重开该错误记录，回放校验退出 0。

## 回放差异的定位

```sh
python3 - <<'PY'
import json
from pathlib import Path
r = json.loads(Path('evidence/exhibition-call.json').read_text())
assert type(r['report']['events'][0]['depth']) is int
r['report']['events'][0]['depth'] = False
Path('bad.json').write_text(json.dumps(r))
PY
python3 quartet.py replay bad.json --json
```

数字 0 改为布尔 false 后，程序正确返回 2 和 `replay-mismatch`。详细信息同时泛指候选、组序、事件、结果与诊断，缺少失配位置；实际差异只有 `report.events[0].depth`。若下一版改善回放解释，复验这份变体时应能定位事件、字段及存档值和重算值，并继续区分布尔值与整数。现实现对这类改动已有正确的拒绝判断。
