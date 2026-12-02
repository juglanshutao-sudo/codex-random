# 实际迭代记录

状态截至 1.1.0：V0/V1 历史执行保留；V1 独立初审确曾通过，但第二次环境丢失后的 raw 证据不可复验，评审者保留历史摘要。V3 可恢复 BFS 与新创作/制造/媒体路线已实际执行，**待新的独立全量复验**。下文分别标记历史与当前运行，没有把文档改名或旧日志当成新功能验证。

## 身份与环境恢复

同一批次 `20261202-d5305138`、P15、owner `/root/p15`、claim 1138。首次执行的未推送 V1 目录因整个环境替换而丢失。恢复继续使用同一项目身份，版本升为 1.0.1。此前的 25 tests、三套几何和媒体仅作为恢复线索；本目录所有成功结果均重新执行产生。Git 与远端保存由根代理处理，项目 owner 未操作 Git。

## V0 — 先执行关键可证伪探针

**目标：** 防止预算被误报无解、跳过中间碰撞、内退后把单件拆成不连接小块。

先写 `docs/design.md` 与 `tests/test_core_risks.py`，在生产模块未恢复时真实执行，得到模块缺失的失败输出 `evidence/recovery-v0-red.txt`。恢复核心模型、搜索、独立扫掠验证和制造模块后，重新执行三项探针，通过记录为 `recovery-v0-core.txt`。

探针分别要求：零节点预算仍为 unknown；A 从 x=0 经 B 的 x=1 到 x=3，即使终点无碰撞仍必须因中途穿透拒绝；两个相邻体素的侵蚀结果是一个闭合实体，且尺寸和解析体积正确。它们是已知答案/反例，不调用实现内部碰撞函数来生成预期值。

随后真实编译和运行保留的 C++ 候选生成器，固定种子 15012026，4³ 轮廓、4 件，扫描上限 200000。当前在零基 trial 54567 达到 12 个群组候选和 4 个直接关键件候选的停止条件。使用 trial 48619 的 group-10，经 A/C 合并和 D→C 单体素转移恢复三套原设计。新计算的三份配方指纹与历史线索一致；实际新日志 `recovery-candidate-scan.txt` 与 `recovery-design-results.json` 已保留。

## V1 — 完整创作、制造与展示链

**已恢复的实质功能：** 内容绑定 JSON 与原子编辑/分支；带节点、状态、时间、深度、半径和群组限制的配置空间 BFS；关键件/顺序/严格前缀约束；另一次首抽最短 BFS；独立连续扫掠及逆序复装；整件侵蚀、闭合流形与 STL 往返检查；STL/SCAD/打印摆放清单；实际 Blender、三角面 Z-buffer 图册和正反影片；完整 CLI 和安装包。

**当前实际结果：** 最终 `python3 -m unittest discover -v` 为 25/25 通过，5.953 秒（`recovery-tests-final.txt`）。此前恢复完整套件首次为 6.244 秒，保留为 `recovery-tests.txt`；没有将运行时间作为性能优越性证明。

三套完整路径层级 1.1.1、2.1.1.1、3.1.1.1，严格递归前缀 1/0/0，独立往返子步 24/32/36，全部通过。按默认边界，完整 BFS 展开 3/47/1172 节点，发现 6/287/5996 状态。显式占据集合 oracle 单独确认最短首抽 1/2/3，以及只移动单件不能启动群组设计。

11 个 STL 全部是闭合、单一表面连通、正体积网格。OpenSCAD 2021.01 实际读 SCAD 后输出 binary STL，与直接 STL 的体积/边界一致。三套 Blender 4.3.2 Cycles CPU 海报实体渲染完成；两部 12 fps 影片分别 200/232 帧，已解码 6 个关键帧各自检查。视觉自查记录在 `visual-review.md`，不能替代独立评审。

wheel 1.0.1 已实际构建。隔离安装使用 `python -I`，断言导入路径位于安装目标，三套随包预设均能 init/solve/validate，导出和硬状态上限也通过；所有包内 Python/预设文件与当前源文件逐字节比较一致，证据 `package-smoke.json`。

最终整理发现非对象JSON在import/render入口可能触发属性异常；改为先做类型/配方验证。本次手动反例确认两者清楚报错且不创建目标，记录在 `malformed-inputs.json`；随后重新构建wheel、隔离烟测和运行25项套件。`scripts/reproduce.py --out-dir build/reproduce-check` 也已实际跑通，保留其测试与三套结果报告，删除重复制造临时产物。

**保留的失败和边界：** 节点0/1、状态1、深度1、半径0、仅单件移动均输出 unknown；将群组设计要求为严格直接关键件前缀返回 unknown。入门作品要求首抽最小级别4仍可拆但 targets_met=false。篡改轨迹群组、错首件、未越过分离平面、陈旧指纹和不完整动作均拒绝。V1 没有搜索前沿恢复、旋转搜索、实际打印或普适任意三角汤自交验证。

## V2 — 原独立初审与第二次环境恢复

原 creative reviewer 曾真实完成并通过 25 tests、独立连续扫掠和逆装配 oracle、11 原 STL/4 新 STL、OpenSCAD 与两部完整视频检查。第二次整个环境丢失后，该次未保存的 raw 材料无法恢复；评审者恢复 `docs/reviews/creative-v1.md/.json` 为历史摘要，明确 `historical_verdict: pass`、当前 `verdict: unable_to_verify`。本 owner 未改动其报告，也不以历史摘要冒称新复验。

根代理从已保存源码恢复本目录，并实际重跑缺失 31 项产物：28 项与旧 SHA 相同；3 张 hero 为新的 Blender 渲染。root 记录及旧/新 SHA 复制保留为 `evidence/v3/recovery2-artifacts.json`。本 owner 在 V3 逐张查看三图，核对入门合并件、群组四件和改动底角的几何差别。原海报是保留的旧组合图，不声称已经重新嵌入三张新 hero。

旧 `evidence/source-manifest.json` 保留 SHA `ec9f9bc2e79e8ab6e6a15e31fa3c681df8196cf84fe53c08d8ca1c7dfa6e8b74`，作为历史交接记录。`scripts/make_manifest.py` 已明确保护它；当前清单另用 `scripts/current_manifest.py`，排除评审/owner/iterations/状态 metadata，避免自引用循环。

## V3 — 内容/版本绑定的完整搜索前沿

先冻结 `docs/design-v3.md` 的状态契约、恢复成本、完整性边界与验证矩阵，再编写核心。最先执行的三项恢复探针因模块尚未实现真实失败，保留 `evidence/v3/core-red.txt`；实现后同三项通过于 `core-first-run.txt`。版本升为 1.1.0。

`SearchTask` 保存有序状态表、可重建的完整 visited、FIFO、父链、深度、已展开索引、当前组候选表/游标和 pending 子节点。开始节点、查询候选、入队分别是原子工作；状态预算不再迫使下次重做已查询候选。`SearchSession` 保存完整与首抽两个任务，原先的单件/群组动作顺序和关键件/严格前缀语义不变。预算累计，只有资源可增加，几何/目标/深度/半径/组大小/软件/引擎版本改变均拒绝恢复。

gzip 封套使用 canonical JSON、正文 SHA-256、mtime=0、无文件名头。加载验证父边、visited 唯一性、队列顺序、游标、pending 与工作守恒。每次加载的真实几何重建和父边校验另计，未掩盖为零成本。相同快照可分支，旧写者不能覆盖已前进文件；checkpoints 不使用 pickle、不承诺恶意重封历史的认证。

### 实际失败与修复

1. 新 16 项矩阵第一次 15 通过、1 失败：Python `False == 0` 使展开索引类型混淆漏检。`matrix-first-run.txt` 保留原失败；修复恢复边界的精确 int/bool 检查。进一步根父索引 `-1.0` 的真实反例留 `root-parent-red.txt`，同一类型边界修复后 `type-boundary-green.txt` 的 5 项均通过。
2. 真实 CLI 反例把结果 JSON 路径设成输入 checkpoint，同时另存分支，原实现会覆盖输入。失败见 `cli-alias-red.txt`；现在在运行/创建分支前同时检查输入与输出路径互异，原文件不变。
3. 新自定义长标题在海报上溢出。实际看图发现并保留 `visual-failure-poster.png`，将主标题接入现有宽度适配后实际重渲染，见 `visual-fix-run.txt` 和 `docs/visual-review-v3.md`。不通过改短示例名掩盖渲染入口问题。

### 当前数学、CLI 与制造证据

完整 49 项套件通过（初次集成 `evidence/v3/integration-green.txt`；最终代码 49/49、28.683 秒见 `evidence/v3/tests-final.txt`）。`tests/graph_oracle.py` 只用 collections/itertools，独立显式占据集合、逐子步射线、规范化和 FIFO，不调用生产 BFS/Space/碰撞表。人工两/三件小图、入门完整图、群组完整图及三套首抽图的发现顺序、父链、路径和工作与生产一致。

`scripts/reproduce_v3.py --out-dir evidence/v3/run --render --blender --video` 实际完成。三套原设计连续/分段的逻辑状态逐项相同；完整展开/发现仍为 3/6、47/287、1172/5996，双任务工作为 47、4083、108190。首抽 1/2/3，严格前缀 1/0/0，连续扫掠及逆向回装各 24/32/36 子步。全图/父链摘要和每个切点见 `search-matrix.json`。

真正的新进程 CLI 路线从 paired-slide 开始，分支设 B 首抽、转移 `(0,0,0)` D→C、格距 10 mm、单面内退 .15 mm。在状态预算以 43 单位暂停；增状态额度后仅做一次 pending 入队，以 44 单位暂停；再以 5044 单位停在节点内部；最后 108190 单位完成，与连续运行的状态/父链摘要及工作完全一致。SIGINT/SIGTERM 在真实进程已工作 1659/1139 单位时暂停，恢复同样完成。信号时机导致具体切点随机器变化，不将这两数字当作重复运行的固定答案。

新 4 STL 与原 11 STL 当前重读审计全部闭合单连通正体积。新 A 件经实际 OpenSCAD 往返，体积 9438.970289 mm³、与直接 STL 差 0、边界相同。新 Blender、图册、尺寸目录、正反影片真实生成；影片 232 帧/19.333 秒、完整 ffmpeg decode 退出 0，六帧接触表实际查看。原两部影片亦在 V3 完整解码，原 3 hero 的当前字节单独绑定。

当前实跑保存 38 份无损 gzip 检查点，最大 54191 字节。它们包含实际全部状态，没有为了上传限制裁掉 visited/父链。固定深度、半径或组大小前沿耗尽仍为 unknown；终态再次恢复无新增 BFS 工作；checksum 的恶意重封边界明确保留。加载前的初始化和 SIGKILL 不承诺捕获，文件锁也不承诺分布式或断电持久性。

当前独立审查仍 pending。最终源码/产物冻结由根代理交原 creative reviewer；此作者报告与自查不会替代审查结论。
