# 实施与核验

## V0 · 用三张表构造反例

[原型](v0.py) 将含 alpha 的老表留在合并范围之外。新表包含 alpha 的墓碑与 beta 的值。在部分归并时提前丢弃墓碑，读取复活 alpha；保留墓碑则只剩 beta。命令 `python -B v0.py`，双路径原始输出见 [v0.json](evidence/v0.json)。由此确定仅在覆盖全部老表时回收墓碑。

## V1 · 可恢复的本地存储引擎

实现逐条同步 WAL、带摘要的原子替换清单、真实有序表、独占会话、按年龄连续的多路归并、点查和区间读取、自动晋级与手工部分合并。用 [示例](sample.jsonl) 生成可打开的 [样本库](evidence/example.db/) 和 [完整 CLI 输出](evidence/sample-output.json)。

- `python -B -m unittest -v test_strata` 运行 6 个用例组，覆盖 960 个随机操作逐步比对、24 次分段打开、七个进程退出边界及输入/校验/并发检查。[测试原始记录](evidence/v1-tests.txt)
- `python -B compare.py` 在两套真实文件上比较固定轨迹，165 个查询与字典模型一致，合并写字节数与表探测数均发生变化。[比较原始记录](evidence/comparison.json)
- 当前点查在每张可能命中的表内从头顺序读取。V3 可通过带偏移的稀疏索引减少解码记录数，并以相同轨迹、端点、恢复后读取与热键对照检查收益。
- 本阶段为负责人自测。独立复核、问题处置及回访由上级协调。

## V2 · 将人工布局核对做成只读审计

[普通独立审查](reviews/review_systems.md) 对 V1 未报功能缺陷。审查用三次真实退出确认，部分合并跨越发布点时未 flush 的 m 可从 WAL 恢复，旧 x 被墓碑遮住，重插得到序号 7。负责人复跑了审查人给出的原探针，保留三次退出、恢复后的 3/2/2 张表及半合并和全合并的行数。[复跑数据](evidence/v2-crash-probe.txt)

将原先依赖人工核对的部分纳入 strata.py。每次打开均逐行验证数据结构、键序、表内序号唯一、各表序号区间的新旧顺序、计数、边界、长度和 SHA-256。新的 `verify` 从只读文件描述符读取，报告 WAL 有效前缀、未发布临时文件和撕裂的尾部，并保留这些恢复现场。常规打开沿用修复路径。用重新计算了校验和的错元数据、错行序和错序号做负例，以区分内容结构验证与单纯摘要验证。`python -B -m unittest -v test_strata test_integrity` 的 9 组通过；`python -B strata.py evidence/example.db verify` 报告两表五行。[V2 测试](evidence/v2-tests.txt) · [旧库审计](evidence/v2-example-audit.json)

## V3 · 用真实偏移减少查询解码

strata.py 在 flush/compact 写文件的同时记录每第 16 行的起始字节。MANIFEST 与活动表在同一次版本切换中发布。查询按二分得到的键向下取整到锚点；线性对照使用相同活动表、WAL 和逻辑归并。旧库与新表可混合读取，旧表仅在正常重写时升级。test_index.py 覆盖 V1 样本原地重开、混合读、删除后重插、完整归并、索引项边界、已重签名的错误偏移/错误键/布尔偏移、两个带真实非零偏移的发布中断位置。

- `python -B -m unittest -v test_strata test_integrity test_index`，13 组通过。[V3 测试](evidence/v3-tests.txt)
- `python -B compare_index.py`，固定种子、两张校验和相同的表、226 个参考答案，48 个锚点增加清单 758 字节。96 次均匀点查的解码量从 1,016,513 下降到 56,203 字节，全扫描的 38,797 字节保持相同。结果描述读路径的解码工作，暂未测设备性能。[索引对照](evidence/v3-index-costs.json)
- `python -B compare.py`，原 316 步轨迹、165 个答案摘要及合并字节数与封存的 V1 记录一致。[V3 热点轨迹](evidence/v3-comparison.json)
- `python -B reviews/systems_probe.py`，原审查人的未 flush 键、墓碑与三次退出场景仍通过。[负责人复跑记录](evidence/v3-crash-probe.txt)

只读审计仍须持锁；每次打开均线性读取并核验整库，耗时随数据量增长。实机断电及硬件缓存仍未测。本记录区分原独立审查与负责人自测，V3 独立回访由协调者安排。
