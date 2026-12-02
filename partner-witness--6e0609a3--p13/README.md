# Partner Witness · 查一对人能否出现在稳定匹配里

C 把四个对象依次排为 **w、y、x、z**。在示例的两个极端稳定匹配中，C 分别与 w、z 配对。排名第三的 x 也能成为 C 的伴侣，排第二的 y 却无法实现。输入双方偏好，工具可以给出每个可行组合的一份完整分配，也可以解释一个指定组合为何必然失配。[示例偏好](examples/holes.json) · [逐对证书及伴侣图](examples/holes-atlas.json)

## 三分钟复现

在本目录运行，需 Python 3.10 或更新版本，仅使用标准库。

```sh
python partner_witness.py pair examples/holes.json C x
python partner_witness.py pair examples/holes.json C y
python partner_witness.py map examples/holes.json -o atlas.json
python partner_witness.py verify examples/holes.json atlas.json
python partner_witness.py check examples/holes.json examples/unstable.json
```

第一条给出 A–w、B–y、C–x、D–z。第二条固定 C–y，y 原先更看好 B 和 A，因此 B、A 各自必须匹配到比 y 更喜欢的对象。两人的首选都是 y，均没有合格残余对象。第三条导出全部 16 个决定，第四条重新读取文件，输出 `verified: true` 和 `decisions_checked: 16`。最后一条检查人为提交的分配，在原排名中找到 B–y 这对阻挡者。B 当前配 w，y 当前配 A，双方都愿意改配。

### 准备与读取数据

- 输入 UTF-8 JSON 对象，`left` 与 `right` 各含相同正数个对象。键为非空姓名或代号字符串，值为对侧全体按严格偏好从高至低排列的数组。两侧可使用相同的代号，由位置区分。并列、漏项、重复选项、重复 JSON 对象键和非等规模输入都会报错。[最小双人示例](examples/unique.json)
- `map` 的 `partners` 按该左侧参与者自己的偏好顺序列出所有可行伴侣，`decisions` 逐一给证，`extremes.left/right` 分别记录左、右提交提议时的完整匹配和轨迹。每对的“可行”是各自存在一个匹配，多个可行要求同时成立需要另外判定。
- `pair PROFILE LEFT RIGHT` 接受一对指定对象。标识符以连字符开头时可运行 `pair -- PROFILE -研修 --接收`，输出选项放在双连字符之前。`supported` 携带 `matching`，从左映射到右。`rejected` 携带两端截断条件、剩余匹配、两侧落单者及全部提议。`must_beat_right` 列出必须比固定右端找到更好对象的左侧成员，`must_beat_left` 对称。
- 每条提议为数组 `[发起人, 接收人, 被拒人]`。被拒人为 `null` 表示首次暂留，等于发起人表示立即拒绝，其他值表示替换旧暂留人。拒绝证书的发起人均在左侧，极值轨迹以相应一侧为发起方。
- `verify PROFILE REPORT` 校验偏好指纹、逐步重放拒绝记录，检查可行证明的完整匹配及原偏好下全部阻挡对。整图还核对边的唯一性与覆盖、图与各决定的一致性、两个极值的提议历史。JSON 键的重排不影响指纹，偏好顺序改变会影响指纹。
- `check PROFILE ASSIGNMENT` 读取左到右的完整双射并列出全部阻挡对。[示例分配](examples/unstable.json) 每条命令默认将 JSON 写入标准输出，`-o FILE` 可写入文件。正常完成及有效拒绝证书返回 0，`check` 发现阻挡对返回 1，输入、读写或证书错误返回 2。

## 为什么固定后可以判定

若一对未配对的参与者都更偏好对方，他们就阻挡现有分配。先预留指定对 (a,b)，为其他人的可选对象设定两个条件。

1. 对每位 a 更偏好于 b 的右侧成员 q，q 的伴侣必须优于 a，否则 (a,q) 阻挡。
2. 对每位 b 更偏好于 a 的左侧成员 p，p 的伴侣必须优于 b，否则 (p,b) 阻挡。

残余边必须同时满足两端条件。原问题中包含 (a,b) 的稳定匹配去掉此对后，必然给出残余图中的稳定完美匹配。反过来，残余稳定完美匹配回填后，固定两端与其他人之间的阻挡已由条件排除。每一条被截断的残余边，也至少有一端拿到了比截断线更好的现伴侣，所以不会在回填时产生阻挡。保留下来的边由残余稳定性保证。

工具在残余图上让左侧依次提议。若有人耗尽选项，拒绝历史证明其没有任何稳定伴侣。证明可按拒绝的先后归纳。假设这次被拒者与接收者是某个稳定匹配中的一对。接收者刚暂留了更喜欢的提议者；该提议者在到达这里前，曾遭所有更偏好的人选拒绝。按归纳假设，其在假想匹配中无法获得这些更好人选，故会与接收者形成阻挡，矛盾。程序在成功回填后再按原排名逐边检查。一个指定对用时与工作空间均为 O(n²)，遍历 n² 对用时 O(n⁴)。完整证书 JSON 最坏需要 O(n⁴) 空间。模型仅覆盖严格、完整、一对一、两侧等规模的偏好。

### 一张有完美配对的残余图也会拒绝

在另一个样例中固定 D–w，合格集合为 A→{y}、B→{x,z}、C→{x}。残余图存在 A–y、B–z、C–x 的完美配对，但 B 与 x 互相更愿意改配。提议历史里 B 先占 x，C 随后被 x 拒绝而耗尽选项。这份证书显示，仅数可用边或求无偏好的完美配对都会高估可行性。[争用样例](examples/contested.json)

```sh
python partner_witness.py pair examples/contested.json D w -o rejection.json
python partner_witness.py verify examples/contested.json rejection.json
```

## 依据与使用场景

- Gale 与 Shapley（1962）的《College Admissions and the Stability of Marriage》第 12 页给出拒绝历史的归纳和提议方最优性。此处把延迟接受用于逐条受约束的残余问题，并在原始排名中检查见证。[原文，第 12 页](https://cramton.umd.edu/market-design-papers/gale-shapley-college-admissions.pdf#page=5)
- Boehmer 与 Heeger（AAMAS 2023）的《Adapting Stable Matchings to Forced and Forbidden Pairs》研究已有匹配、多个强制与禁止对以及改变幅度，涵盖更广的偏好模型。本作把目标限定为单个强制对的存在性，从而可以为整张可行伴侣图附上可逐步核验的证书。[论文摘要与第 1 节](https://www.southampton.ac.uk/~eg/AAMAS2023/pdfs/p985.pdf)
- NRMP 面向申请者的分步说明公开展示首选尝试、暂定接纳和替换。这提供了现实中解释排名分配过程的需求依据。教学者可在此检查每次提议及被拒者。实际 NRMP 涉及职位容量等规则，本工具只在上述一对一模型中使用。[NRMP 算法说明](https://www.nrmp.org/intro-to-the-match/how-matching-algorithm-works/)

三项参照经原文页面核对。样例由本项目生成，未使用真实申请者资料。

## 验证与版本

```sh
python -B v0_probe.py
python -B -m unittest discover -s tests -v
python -B oracle_sweep.py
```

独立穷举程序直接枚举双射并从偏好定义检查稳定性。对 n=1、2、3 遍历所有有标号偏好表，对 n=4 至 7 取固定种子的偏好样本，每个样本仍枚举全部 n! 个双射。共对照 46,789 张表、359,169 个双射、422,837 个逐对决定。穷举只用于验证。样例生成使用种子 47 找到第 41 张表，争用样例由种子 301 对 A–D、w–z 顺次随机排列得到第一张表。[穷举输出](evidence/oracle-v1.txt) · [单元与 CLI 往返测试](evidence/tests-v1.txt) · [版本记录](ITERATIONS.md)

### 用原始排名解释一个结果

运行 `python3 partner_witness.py explain examples/contested.json D w` 可查看 C 的每个原始选项。每个选项均给出占用、会导致阻挡的两人，或在第几次提议中被哪位排名更高的人取代。对于可行查询，输出完整分配及双方各自的名次。解释直接取自通过验证的证书，可使用 `-o FILE` 留存。[D–w 争用实例](evidence/v3-contested.txt)

[独立初审、修正及冻结版本复验](docs/reviews/README.md)
