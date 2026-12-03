# P16 独立终验 · 图对换剪枝与证书重放

**结论：冻结版本在登记的默认图子集和预算语义内通过本次终验。** K₃,₃ 的重复分支问题得到改善。等价报告可从原文件重放，错误映射会指出缺失的边和来源行。验证器能分清不等、未决及错误证书。

评审人 /root/p13，2026-12-03；曾提出选题候选和评审 V1，未参加本项目实现。对提交 b97a0f227fc9a46a15dfd70ad947fcb8fca172e6 的松散对象独立校验 SHA-1，提取项目子树 183f3e0cccffbcf9e58e8d2d4139a1622eee87bb 至 /tmp/umber-p13-review-p16/V3。CPython 3.12.14。全部 13 项 unittest 通过，probe.py 和 symmetry_probe.py 输出分别与 V0/V2 保存证据逐字节一致。

## 独立枚举与见证核验

我生成四个固定顶点上所有 4096 种无自环有向边子集。对每张图独立置换四个点的全部 24 种编号，取最小邻接掩码作为同构类标识。此处未出现的孤点在掩码真值中视为补齐到四点，RDF 输入仅记录实际出现的端点。逐项比较剪枝和无剪枝的规范全文，并做双向映射检查，结果共 218 个同构类，无错误拆分或合并。655 张图的访问分区减少。对算法记录的 756 组对换见证逐一替换原图所有主语与宾语，边集合全部保留。这个枚举扩展了作者三点含自环预言机的规模，未检验任意图规模。

剪枝只合法地跳过同一分区类内可独立交换的两个标签。两个候选在其他节点固定时互换，未触及的边天然保留，实现对受影响边做全量检查。三棱柱的旋转需要同时移动多个点，因此在此机制下没有节省。

## 旧版反例与两个计数预算

使用上轮我生成的六点三棱柱与完全二部图 K₃,₃。两图均有 18 条有向边和相同的入出度，三角形数量分别为 2 和 0。以下实测中的每对预算值依次表示最后一次未决、首次完成。每次未决均不返回 canonical 或 mapping。

| 输入与模式 | 分区预算边界 | 完成时叶数 |
| --- | --- | ---: |
| 三棱柱，剪枝及 exhaustive | 18 / 19 | 12 |
| K₃,₃，剪枝 | 8 / 9 | 2 |
| K₃,₃，exhaustive | 126 / 127 | 72 |

K₃,₃ 的两种搜索均生成同一 SHA-256（db4ca82fbc85bddce004b98fbddac019ed3949150f287e45338d317ec6f8bf97），与 V1 相同。整对默认比较在分区预算 18 返回未决，19 返回不同。另以 verify.py 从该次 CLI 新生成的报告枚举双射，719 次为 undecided，720 次为 verified/different。这是独立验证器的双射预算，和主程序的分区预算单位不同。

## W3C、篡改与验证范围

使用上轮从 W3C 固定发布源提取的两份 test020。verify.py 用零次枚举重放 3 个空白节点、4 条关系，返回 verified/equivalent。将左报告首个来源行改为 100 后返回 invalid，并指出 left.source_lines。交换 e1、e2 的左到右映射后返回 invalid，诊断指向源文件第 2 行和缺失的 B 关系。删除等价见证且声称这两份 W3C 文件不等，验证器在六次预算内找出同构反例。

为实际核验 README 声明的边界，我又同时交换两侧每个证书的 c0/c1 编号，重新生成一致的文本、摘要和来源行，使其与原规范全文不同，保留真实的跨图同构映射。验证器给出 verified，符合它验证图关系、逐侧来源及摘要的承诺。证书接收者若需要确认编号极小性，应重跑规范搜索。剪枝和验证器的预算也不限制解析耗时或总内存。

## 复现入口

冻结项目目录内可运行以下核查。K₃,₃ 与三棱柱的独立生成器见 [V1 系统评审](system-v1.md)。本轮额外枚举、证书变异与原始数字分别保留于 /tmp/umber-p13-review-p16/finalcheck.py 和 final-results.json。

```sh
python -B -m unittest -q
python -B symmetry_probe.py | cmp - evidence/v2/symmetry.json
python -B nameless.py canon examples/k33.nt --budget 8
python -B nameless.py canon examples/k33.nt --budget 9
python -B nameless.py canon examples/k33.nt --exhaustive --budget 127
python -B verify.py evidence/v3/prism-k33.json examples/prism.nt examples/k33.nt --budget 719
python -B verify.py evidence/v3/prism-k33.json examples/prism.nt examples/k33.nt --budget 720
python -B verify.py evidence/v2/w3c-comparison.json examples/w3c-diamond.nt examples/w3c-diamond-relabeled.nt --budget 0
```
