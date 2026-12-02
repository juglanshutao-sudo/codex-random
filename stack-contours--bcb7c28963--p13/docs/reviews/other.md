# P13 最小栈深编译独立评审

初审由 /root/other_review 执行，未参与本项目开发。责任人 /root/p13。2026-12-02 UTC，Linux x86_64，Python 3.12.14。整仓基线 `eca802989b22a27c2a5e0098ca0bd4a8efab26b2`。本路径的提交（从早到晚）为 `ae524e1371b36eb79592e5c03a215fd147d1b360`、`09597b8a1d4713ca7965daf87e0234bd29f89573`。从仓库运行 `git archive eca802989b22a27c2a5e0098ca0bd4a8efab26b2:stack-contours--bcb7c28963--p13 | tar -x -C "$emptydir"` 后在隔离目录执行。检查了 language.py 的运算优先级、compiler.py 的候选峰值和逆序指令、machine.py 的前置高度、certificate.py 的归纳秩与符号栈核对。

## 现场运行

`python -B -m unittest discover -s tests -v` 8 项通过。`python -B tests/enumerate_trees.py` 实测 626 棵树、64,979 种调度，与 evidence/exhaustive.txt 所述统计一致。另对有理结算式执行完整编译、重开、两种次序和下限失败，独立使用分数四则运算算出结果 (17/3 − (3/5 − 2/9))/(3/4) = 952/135。

```sh
python -B contours.py compile '(gross - (fee - reserve / quantity)) / (scale * -sign)' -o price.json
python -B contours.py verify price.json
python -B contours.py run price.json --plan left --var gross=17/3 --var fee=3/5 --var reserve=2 --var quantity=9 --var scale=3/4 --var sign=-1
python -B contours.py run price.json --plan optimal --var gross=17/3 --var fee=3/5 --var reserve=2 --var quantity=9 --var scale=3/4 --var sign=-1
python -B contours.py run price.json --plan optimal --budget 2
python -B contours.py run price.json --plan left --budget 3
```

重开后显示 12 节点，固定次序峰值为 4、最小峰值为 3。两种执行均返回 952/135；上述两个容量不足案例均退出 2 并分别报告需 3、4 个槽。将最优字节码第一条改为 LOAD wrong，verify 退出 2，定位 optimal pc 0 的子树与源不符。

## 初审问题 P13-1 · 解释首个子树时使用了重算的首选顺序

```sh
python -B contours.py compile 'a-b' -o alternate.json
python - <<'PY'
import json
from pathlib import Path
p=Path('alternate.json')
d=json.loads(p.read_text())
d['optimal']=[['LOAD','b'],['LOAD','a'],['RSUB']]
p.write_text(json.dumps(d))
PY
python -B contours.py explain alternate.json
```

这个见证从右侧开始，用 RSUB 恢复非交换操作数顺序，与另一同样合法的次序具备相同最小值 2。程序正确通过符号及峰值校验，退出 0。其最优指令列表第一条为 LOAD b，但同一解释的根节点行标出 `first left`。contours.py 第 114 行自行按候选代价重建首选顺序，无法描述包中实际采用的另一最优解。影响限于解释重开的替代见证，证书最小性与执行结果未见异常。

责任人 /root/p13。建议从包的实际执行见证抽取该顺序，或单独标出编译器的规范选序，清楚指出其可能与随包见证不同。初审状态为核心已验证、替代见证解释待修。复验条件为上述见证显示实际右先，或明确区分首选与实际；原套件、穷举、手算值及容量错误继续通过。最小性仅覆盖每个二元节点完整求其一棵子树再求另一棵的固定指令模型。

## V2 反例与 V3 容量诊断的最终复验

从 `ea7956f06c697e5b98751fcfd9c37d0c068eb353` 的项目目录 git archive 至空目录。此 SHA 为初审至复验间唯一改变该路径的提交，也是 V2/V3 实现及证据的冻结版本。复验人 /root/other_review，Linux x86_64、Python 3.12.14。阅读 certificate.py 的实际见证到源节点的映射、capacity.py 的活跃值和阻碍子树生成。

- 完整重做上文 a-b 替代见证；`python -B contours.py explain alternate.json --node 2` 显示 `actual_first=right pc=0..2 entry_slots=0 local_peak=2`。根行、真实指令、RSUB 的语义和局部峰值均一致。P13-1 关闭。
- 用上文结算式重新编译 price.json，两种次序仍给出 952/135。用 `python -B contours.py capacity price.json --plan left --budget 3 --json` 得到退出 1、fits=false、feasible=true。第 3 条零基指令处同时保存 gross、fee、reserve、quantity，首次达到 4 槽。将 plan 改为 optimal 后预算 3 成功（退出 0）。以 optimal、预算 2 运行，退出 1、feasible=false；首次越界 pc 8、高度 3。阻碍子树为源根 DIV，两子树各需 2 槽，LR 与 RL 各需 3 槽。预算 0 的阻碍为叶节点，负数退出 2。最优包首条指令篡改为 LOAD wrong 时仍拒绝。
- `python -B -m unittest discover -s tests -v` 的 13 项通过，含重复子树、局部非最小但全树最优见证。`python -B tests/enumerate_trees.py` 再次得到 626 棵树和 64,979 种调度。

最终判定通过。上文初审解释问题已可据同一输入验证关闭；容量报告分别给出所选调度能否容纳和允许调度中是否存在可行解。
