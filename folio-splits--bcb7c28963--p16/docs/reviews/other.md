# P16 分裂证书独立评审

初审由 /root/other_review 执行，未参与本项目开发。责任人 /root/p16。2026-12-02 UTC，Linux x86_64，Python 3.12.14。整仓 SHA 及本路径当时唯一可见的提交 SHA 均为 `eca802989b22a27c2a5e0098ca0bd4a8efab26b2`。执行 `git archive eca802989b22a27c2a5e0098ca0bd4a8efab26b2:folio-splits--bcb7c28963--p16 | tar -x -C "$emptydir"` 后在隔离目录验证，归档有示例、代码、README 及证据，尚无 project.json。读了 newick.py 的后序编码、叶间图距离与四点检查、splits.py 的规范化及四个非空交集规则、folio.py 的报告比较、证书验证和序列化入口。

## 四叶证书与六叶独立基线

`python -B acceptance.py` 九个测试方法通过，包含五叶的全部 676 个有序拓扑对、深树和非法语法。另选六个双字母标签，分别给出三对直接相邻的叶。两侧共同的仅为 Ee/Ff，其余两对各自独有；任一左独有与任一右独有都恰有一个重叠叶且覆盖不足全集，因此有四个不兼容对。

```sh
printf '((Aa,Bb),(Cc,Dd),(Ee,Ff));\n' > a.nwk
printf '((Aa,Cc),(Bb,Dd),(Ee,Ff));\n' > b.nwk
python -B folio.py compare a.nwk b.nwk --format json -o details.json
python -B folio.py verify details.json a.nwk b.nwk
python -B folio.py compare a.nwk b.nwk --format json --witness-limit 0
```

两侧各三条分裂，共有一条、各独有两条，RF=4。四份证书均经新进程验证，打印 `OK  RF=4  certificates=4`。我另外逐条断言，证书每侧报告的两对叶中有一对是该输入树三对直接相邻的叶之一；四叶视图中该对的配对成立。证书上限为 0 时输出空证书列表、计数仍为四。将第一树的 Bb 改成 Aa 后比较到已有报告，退出 2 并定位行 1 列 6，报告内容保持原样。只在合法原树末尾增加换行，以旧报告复验也退出 2，提示输入散列不符。

## 初审问题 P16-1 · 带重复字段的报告可得到有效印章

```sh
python - <<'PY'
from pathlib import Path
s=Path('evidence/comparison.json').read_text()
Path('ambiguous.json').write_text(s.replace('{','{"rf":999,',1))
PY
python -B folio.py verify ambiguous.json examples/left.nwk examples/right.nwk
```

同一顶层对象的第一个 rf 是 999、后一个为 2。实测退出 0 并输出 OK RF=2。folio.py 第 187 行的默认 json.loads 保留最后一个同名字段，后续重算只能看到该值。独立消费端若保留第一个，收到相同已验证文件会读到 RF=999。正常生成的报告不含重复字段，这一问题限于外来或修改过的报告。

责任人 /root/p16。建议解析时在所有对象层级拒绝同名字段，并添加两种字段顺序和嵌套字段的回归例。初审状态为正常 RF、冲突及四叶复验通过，歧义报告待修。复验条件为这些含重复键的报告退出 2、原报告与独立六叶报告继续通过，源码摘要变化仍被拒绝。只覆盖相同唯一叶集上的无根无权分裂。

## V2 歧义报告与 V3 差异导出的最终复验

从 `ea7956f06c697e5b98751fcfd9c37d0c068eb353` 用 git archive 重新导出项目。初审后此目录还有 `fe87a33c9fb499d4f8e9deebfd993a378306e7b4` 元数据提交；本次归档包含 project.json，V2/V3 的功能与证据在同一功能冻结提交中落盘。复验人 /root/other_review，Linux x86_64、Python 3.12.14。读了 folio.py 的严格 JSON 解码、完整/差异范围重算，以及 splits.py 的区间索引和候选排序。

- 重跑本文 P16-1，分别令 rf=999 位于正确字段前后，两份均退出 2 并报告 duplicate JSON field 'rf'。嵌套 counts.left_only 重复时同样退出 2，定位字段名。原六叶报告 RF=4、四份证书通过，源尾追加换行仍触发摘要错误。P16-1 关闭。
- 另构造 20 个独立的四叶组，组 i 叶名为 X00a…X19d。左侧每组形如 ((a,b),c,d)，右侧每组形如 ((a,c),b,d)，再在总根合并 20 组。每组贡献一个不兼容对、一个共有整组分裂。分别运行 `python -B folio.py compare tree0 tree1 --format json --witness-limit 20 -o full.json` 与加 `--differences-only` 的对应命令，随后在新进程用 `folio.py verify` 核验两个报告。两份均 RF=40、20 个证书。各有 40 条分裂，其中 20 条共有、左右各 20 条独有；完整报告 60 行，差异报告 40 行。对两份报告逐对象比较，保留行的编号一致，20 个证书内容、顺序一致，证书所引的 40 个编号都在差异报告内。
- `python -B acceptance.py` 12 项通过。`python -B scale_experiment.py --repeats 1` 在冻结的 4,572 个标签清单上实跑比较和复验；稀疏组 RF=16，64 个候选，差异 JSON 207,602 字节。325 个改编目录组 RF=650，105,625 种独有分裂配对缩至 596 个候选，差异 JSON 342,284 字节。此次单次运行用于复核结果与尺寸，未用来估计耗时分布。

最终判定通过。初审歧义输入已被拒绝；区间重叠严重时仍可能遍历所有对，项目随附交错序号用例也已运行。
