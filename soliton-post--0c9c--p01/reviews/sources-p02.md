# P02 独立审查 · 问题与已有工作

批次标记 c990b93，冻结证据 evidence/v1.sha256 中八项全部通过。审查人 P02，未参与 P01 设计或实现。CPython 3.12.14/Linux。

**参照与边界。** 我实际打开 Luby 的定义 11 和定理 12。论文的接收开销界含渐近常数和适当常数 c，项目把 c=δ=0.1、尖峰位置取整明示，不能用论文定理替代其小 k 有限发送截止点测量。Google 源码以整数 m 量化尖峰，项目采用未取整 R 计算幅度，两者用途写得清楚。Screenferry 是工程研究笔记，其场景还含突发擦除和非同步加入；文中的小样本模拟没有被作者当成本实验数值依据。已有工作明确报告了更换解码器会改变有限块长性能，没有算法原创性或通用最优性可主张。[Luby 定义11和定理12](https://pages.cs.wisc.edu/~suman/courses/740/papers/luby02lt.pdf) · [gofountain 源码](https://raw.githubusercontent.com/google/gofountain/master/util.go) · [Screenferry §2.1、2.5](https://raw.githubusercontent.com/jedarden/screenferry/main/docs/research/fountain-codes-and-protocol.md)

**复核与可证伪性。** 从项目目录执行 `sha256sum -c evidence/v1.sha256`、`python -B tests.py -v`（六项通过），再执行 `python -B post.py receive examples/received.json /tmp/0c9-p02/p01-letter.bin` 和 `cmp examples/letter.bin /tmp/0c9-p02/p01-letter.bin`。55 包，初始单块行 5，秩和恢复块数均 24，文件比对退出 0。明确的 H1 可被同条件下非正的配对成功数差反驳；H2 有有限矩阵存在见证。先导方向与正式判据区分清楚，限定于伪随机独立擦除、共享种子、指定解码方法。

**需要修正的叙述。** README 写“其余107格”。本实验有 27 个 (k,丢失率,预算) 条件，各自 4 个编码器，共 108 个方法行。H1 使用同一条件内两行的配对。建议明确 1 个主配对比较，其余 26 个条件和其他方法比较均为描述性，避免读者把方法行当成独立假设。

**有证据的深化。** 我用标准库 gzip+csv 读取 `evidence/trials.csv.gz`，筛选 k=64、loss=0.1、extra_pct=100 并按方法统计 rank==64。稳健 96/96 满秩、87/96 剥离成功；理想 92/96 满秩、72/96 剥离成功（20 满秩停滞、4 欠秩）。初始单块行数为零的个数为稳健 0、理想 8。H1 的 15 个百分点属于“编码器+剥离”指标。建议增加由真实秩直接给出的无错误信道可恢复上限或用全秩 GF(2) 求解器配合逐字节检查，清楚指出与剥离结合后才有当前差值。复验判据为满秩统计及明确的分母；如声称实际恢复，须给出字节校验。此项作为方法范围深化，不改写 H1。

## V3 独立终验

0bb6853，冻结清单 fab79fc4。校验 evidence/v3.sha256 成功。README 现区分 27 个场景、108 个方法行与一个预设配对比较。运行 `python -B tests.py -v` 七项通过；独立运行 `python -B rescue_study.py --out /tmp/0c9-p02/p01-rescue-v3`，10,368 次再次对照，新增 1,934 次完整字节验证，两个输出文件逐字节等于归档。预设格内稳健剥离 87/96、混合解码 96/96；理想剥离 72/96、混合解码 92/96。再次运行命令行对 examples/stalled.json 使用 hybrid，输出三条满秩、零初始单度、恢复成功，cmp 输出与 examples/witness.bin 相同。现在正文中关于“成功恢复”的深化有实际字节验证，主试验与补充研究边界明确。本人所提分母和解码范围问题关闭，通过。
