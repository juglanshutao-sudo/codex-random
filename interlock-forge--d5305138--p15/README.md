# 拆榫工坊 / Interlock Forge

**把连通体素拼件变成可重开的设计、可复核的群组拆解轨迹和带尺寸的制造模型。**

这里的工作单位是一份带内容指纹的 JSON 配方。你可以从原创拼图开始，转移体素、改变公差或首抽关键件，比较新旧方案，再导出 STL、SCAD、动作图册和正反装配影片。编辑、搜索、独立轨迹验证和制造网格检查都是实际执行的代码。

![Paired Descent](media/paired-slide/poster.png)

当前版本 **1.1.0，V3 可恢复搜索已实现，待新的独立复验**。现在能在节点内部暂停，保存完整 FIFO、visited、父链、群组候选游标和已花费工作，在另一个进程增加预算继续。三套原设计的分段搜索与连续搜索得到完全相同的发现顺序、父链、最短动作和工作计数。

项目经历两次环境恢复：1.0.1 的原独立审查确曾通过，但该次原始复验日志丢失，评审者保留了诚实的历史摘要。第二次恢复的 28 项产物逐字节重建，三张 Blender hero 是新的真实重渲染。旧 `evidence/source-manifest.json` 保持历史冻结；当前文件使用 [current-manifest.json](evidence/current-manifest.json)，没有沿用三张旧图的 SHA。V3 的新运行位于 [evidence/v3/run](evidence/v3/run/summary.json)。本项目仅做数字制造验证；尚未打印或测试实物配合。

## 快速开始

核心 CLI 仅依赖 Python 标准库，Python 3.10+；本次实际运行 Python 3.12.16。

```bash
python3 -m interlock_forge init work/puzzle.json --preset paired-slide
python3 -m interlock_forge inspect work/puzzle.json --slices
python3 -m interlock_forge solve work/puzzle.json
python3 -m interlock_forge validate work/puzzle.json work/puzzle.solution.json
python3 -m interlock_forge export work/puzzle.json --solution work/puzzle.solution.json --out-dir work/parts
```

也可以安装包后使用 `interlock-forge` 命令：

```bash
python3 -m pip install .
interlock-forge --help
```

离线渲染需要 NumPy 和 Pillow；`--blender` 需要 Blender 可执行文件，`--video` 需要 FFmpeg 和 ffprobe。核心建模、求解和导出不依赖这些渲染程序。

```bash
python3 -m pip install '.[render]'
python3 -m interlock_forge render work/puzzle.json --solution work/puzzle.solution.json --out-dir work/media --blender --video
```

V3 实际调用 Python 3.12.16、Blender 4.3.2、OpenSCAD 2021.01 和 FFmpeg 7.1.5；精确环境在 [runtime.json](evidence/v3/run/runtime.json)。没有浏览器界面，也没有浏览器验收记录。

## 保存暂停的搜索，再增加预算

以下命令对同一份配方跨进程续跑。状态预算为 1 时，合法子节点已经算出但尚未入队；它会保存在检查点中。随后增加状态额度，只执行一个原子工作便主动暂停，再继续至完成。

```bash
python3 -m interlock_forge init work/resumable.json --preset changed-key
python3 -m interlock_forge solve work/resumable.json --states 1 --checkpoint work/search.gz
python3 -m interlock_forge checkpoint-info work/search.gz
python3 -m interlock_forge resume work/resumable.json work/search.gz --add-states 99999 --pause-after 1
python3 -m interlock_forge resume work/resumable.json work/search.gz --add-seconds 30
python3 -m interlock_forge validate work/resumable.json work/resumable.solution.json
```

`--checkpoint-out work/branch.gz` 保留原快照、另存分支。`--add-nodes`、`--add-states`、`--add-work`、`--add-seconds` 增加累计额度；已有工作不会重算或归零。`--pause-after N` 按本次额外工作数暂停，0 可保存初态。带检查点运行在显示 `Search ready` 后，可用 Ctrl+C/SIGINT 或 SIGTERM 请求有序暂停。信号 handler 只设标志，保存发生在原子操作边界；SIGKILL、断电、初始化阶段不在这项承诺内。

配方内容、目标、深度、半径、组大小及软件/引擎版本改变时，旧快照会被拒绝。重复加载同一快照允许确定性分支；后来保存的过期实例不能覆盖已经前进的文件。checksum 用来检测意外损坏，不是身份认证，也不承诺识别恶意改写后重算 checksum 的伪造搜索历史。格式、锁文件、预算、加载开销和完整性边界见 [checkpoint-format.md](docs/checkpoint-format.md)。

V3 的实际新创作样例把 paired-slide 的一个体素从 D 转到 C，改成 B 首抽、10 mm 格距、0.15 mm 单面内退。它依次在 **43、44、5,044** 个累计工作单位保存，最终以 **108,190** 单位完成，两次联动预移后抽出 B。每条 CLI 都在新进程执行；新的 4 件 STL、OpenSCAD 往返、图册和 232 帧影片保存在 [custom](evidence/v3/run/custom/recipe.json)。

![可恢复搜索后的 40 mm 新设计](evidence/v3/run/custom/media/poster.png)

## 三套原创研究作品

每套都填满 4×4×4 的名义立方体。默认格距 12 mm；名义外形 48 mm，制造边界向内退让后最大外尺寸 47.76 mm。零件数量、归属、首抽目标和实际轨迹保存在各自配方中。

| 作品 | 零件体素数 | 指定首抽 | 最短首抽级别 | 完整路径层级 | 严格递归前缀 |
|---|---|---|---:|---|---:|
| [01 Apprentice Loop](examples/apprentice.json) | A26 / B8 / D30 | A | 1 | 1.1.1 | 1 |
| [02 Paired Descent](examples/paired-slide.json) | A10 / B8 / C16 / D30 | A | 2 | 2.1.1.1 | 0 |
| [03 Second Key](examples/changed-key.json) | A10 / B8 / C17 / D29 | B | 3 | 3.1.1.1 | 0 |

**首抽级别与严格递归深度是两个不同量。** 这里提供三个不同首抽级别的设计；后两套需要群组预移，因此初态不符合“只有一个直接可动关键件”的严格递归条件。工具会如实报告其前缀深度 0。表中没有把层级 2、3 冒称为严格递归深度 2、3。

入门作品将原始候选的 A、C 合为一个连通件，A 可向 −Z 直接抽出。群组作品没有任何初始单件可动方向，必须先将 A+C 一起沿 −Z 移动一个体素，再抽出 A。第三套将 `(0,0,0)` 从 D 转给 C，设定 B 为首抽件；所选路径先做两次 A+C 的 −Z 预移，再将 B 沿 +Y 抽出。**`first_key` 是创作者指定的路径约束，不是全局唯一关键件的证明。** 例如，原群组作品改为指定 B，也有首抽级别 3 的路径。

生产求解器使用差集碰撞表；[独立首抽 oracle](tests/occupancy_oracle.py) 使用显式占据集合重新计算，得到 A1、A2、B3、B3。只允许单件移动时，群组作品的 oracle 仅访问初态 1 个状态即无后继。完整证据在 [independent-oracle.json](evidence/independent-oracle.json)。

![两次群组预移](media/changed-key/assembly-atlas.png)

## 从已有作品改出新拼件

下面是一条完整的分支工作流。输出路径须尚未存在；`edit` 默认原子更新当前配方，任何连通性或重叠错误都不会写坏原文件。

```bash
python3 -m interlock_forge init work/original.json --preset paired-slide
python3 -m interlock_forge solve work/original.json
python3 -m interlock_forge revise work/original.json work/new-key.json --first-key B --min-level 3 --title 'My second key'
python3 -m interlock_forge edit work/new-key.json --transfer 0,0,0 D C --note 'Extend C and change the lower seat'
python3 -m interlock_forge solve work/new-key.json
python3 -m interlock_forge compare work/original.json work/new-key.json -o work/comparison.json
python3 -m interlock_forge export work/new-key.json --solution work/new-key.solution.json --out-dir work/new-parts
```

`edit` 支持重复的 `--add PIECE X,Y,Z`、`--remove PIECE X,Y,Z`、`--transfer X,Y,Z FROM TO`，以及 `--new-piece`、`--rename OLD NEW`、`--colour PIECE '#RRGGBB'`、`--pitch`、`--inset`、`--title`。需要在同一事务内完成新零件的体素分配，最终每件须非空、面连通，零件之间不重叠。仅棱接触或角接触会被拒绝。`-o` 可另存编辑结果。

```bash
python3 -m interlock_forge edit work/new-key.json --inset 0.16 --colour A '#bd8531'
python3 -m interlock_forge revise work/new-key.json work/ordered.json --order B,A,C,D
python3 -m interlock_forge revise examples/apprentice.json work/strict.json --recursive-depth 1
python3 -m interlock_forge init work/blank.json --size 4 --pieces 4
```

空白起点是便于编辑的连通分层分块，没有互锁承诺。可用 `--first-key any` 清除指定首件，用 `--order ''` 清除顺序前缀。手工编辑 JSON 后须执行 `import input.json new.json`，重新检查几何并计算指纹；直接拿修改后的旧证书继续导出会失败。

每次修改增加 `revision`，记录父内容指纹和说明，并删除旧 `analysis`。配方、证书和制造清单通过 SHA-256 绑定。`solve` 会留下可读的搜索边界、完整动作、指标和独立验证结果，配方中的分析摘要只是便于重新打开的提示。

## 搜索究竟证明什么

搜索状态由活动件集合与每件的整数位移构成，整体共同平移会被约去。每个预备动作沿 X/Y/Z 正负方向移动一个单位，可作用于允许大小内的任意非空真子集。抽出动作只作用于单件，要求其前方整条轴向射线无碰撞，并记录越过其余活动件包围盒分离平面的有限距离。已抽出的零件放到场外，逆序装配时才重新引入。

| 结果 | 含义 |
|---|---|
| `solved` | 找到完整动作证书；CLI 还会独立验证后才保存成功结果 |
| `unknown` | 本次预算、位移/深度/群组限制或目标约束内没有完成所需分析；不推出全局无解 |
| `finished: false, resumable: true` | 资源耗尽或主动暂停，完整前沿仍可增加额度继续 |
| `finished: true, resumable: false` 且 unknown | 固定搜索图前沿确已耗尽；增加资源不改变图，修改问题须重新搜索 |
| `targets_met: false` | 有合法拆解，但创作者的最短首抽级别等目标未满足 |
| `minimum_proven: true` | 在声明的整数轴向动作、目标和群组大小内，首抽 BFS 在未遇到半径/深度剪枝时先找到该最短级别 |
| `recursive_prefix_depth` | 从初态开始、每次仍至少有三件时，连续满足严格直接关键件条件的拆解段数 |

级别是“该阶段预备单位平移次数 + 一次抽出”。一条 +5 的抽出算一个抽出动作；两次 −1 预移计两次。完整路径在搜索边界内最小化总动作数，其后续阶段层级不分别声称是全局最优。最短首抽另做 BFS，避免靠绕路或空循环满足 `--min-level`。

严格递归前缀要求：每个指定阶段只有一个可直接抽出的关键件，所有合法初始群组移动只能是该单件或其余整体的等价反向运动。预备群组运动不被算进严格前缀。`--recursive-depth` 会真正约束搜索；将群组作品要求为深度 1 会返回 `unknown`，独立验证器也会拒绝将散块伪装成严格互锁的轨迹。

```bash
python3 -m interlock_forge solve work/puzzle.json --nodes 50000 --states 100000 --seconds 30 --depth 40 --radius 6
python3 -m interlock_forge solve work/puzzle.json --states 1
python3 -m interlock_forge solve work/puzzle.json --max-group 1
```

节点和已发现状态的硬预算分别作用于完整与首抽两个任务；`--work` 和 `--seconds` 是整个会话的累计额度。V3 顺序执行完整拆解、最短首抽两项任务。完整路径已找到而首抽尚未完成时，整体仍显示 unknown，任务表保留已找到结果。时间在原子工作之间检查；单次原子操作可能越过时间边界。初始化、恢复验证和压缩保存有独立开销记录。正常保存 unknown 的 CLI 退出码为 0，自动化应检查结果 JSON。

一次工作单位是开始节点、查询一个候选或入队一个新状态。发现表、父链、FIFO 与工作计数必须在分段/连续运行间相同；实际秒数及恢复开销不要求相同。首抽最短性的空间/动作范围不因保存功能扩大。

支持 2–8 件，编辑/制造最多 4096 个体素，求解最多 256 个体素，坐标范围 −64…64。旋转、斜向运动、非整数转向位置、弹性、摩擦和制造后额外间隙运动均不在证明范围内。完整尺寸边界和数据格式见 [format.md](docs/format.md)。

## 独立轨迹验证与制造

[validator.py](interlock_forge/validator.py) 不调用搜索碰撞谓词。它将每条动作拆成单位子步，检查实际连续扫掠体与所有静止体素盒是否有正体积交叠，复核首件、顺序、严格前缀、分离平面和完成度，然后把所有动作反放，检查每件精确回到原坐标。接触允许，穿透拒绝。端点安全但中途穿过另一件的伪造轨迹在 V0 和完整测试中被拒绝。

网格采用整件多立方体的正交 L∞ 侵蚀：边界内退，内部共享面处保留连接桥。它不会把每个体素单独缩小成互相分离的小方块。输出前分别检查无向边恰被两三角面共享、相邻绕向一致、顶点邻域为单环、单一表面连通分量和正体积，并在 binary STL 序列化后重新焊接顶点、复核尺寸与体积。

| 制造参数 | 默认值与解释 |
|---|---|
| 单位 | mm；STL 本身不带单位，清单和 SCAD 明示毫米 |
| 体素格距 | 12 mm；支持 1–100 mm |
| 单面内退 | 0.12 mm；需 `0 ≤ inset < pitch/4` |
| 平面对接名义间隙 | 0.24 mm = 两倍单面内退 |
| 文件坐标 | 每件 STL 保留原装配坐标 |
| 打印摆放 | `print-plate.scad` 平移各件到 Z=0，并沿 X 分开；没有切片/支撑优化承诺 |
| 精度 | binary STL 为 float32；清单记录序列化后的尺寸/体积核验 |

每个导出目录含单件 STL、单件 SCAD、`assembly.scad`、`print-plate.scad`、完整配方、动作证书、验证报告与 manifest。`--geometry-only` 允许仅输出几何，同时明确标为未经动作认证。默认导出要求完整解，拒绝未知、部分或陈旧证书。

V1 的 **11 个零件**及其数字证据保留。V3 从实际序列化 STL 重新审计这 11 件，并新增 **4 件** 10 mm 格距模型，共 **15 件**闭合、单一表面连通、正体积。新的 A 件由 OpenSCAD 实际执行 `SCAD → binary STL` 后体积 **9438.970289 mm³**，与直接 STL 的边界及体积一致；见 [fabrication.json](evidence/v3/run/fabrication.json)。旧 12 mm A 件体积 16630.260587 mm³ 的历史证据仍在 [scad-roundtrip.json](evidence/scad-roundtrip.json)。这些是数字几何一致性证据；适用材料、打印方向、悬垂、收缩和实际间隙仍需制作验证。

## 已生成的媒体

| 内容 | 入口 |
|---|---|
| 群组预移图册 | [Paired Descent atlas](media/paired-slide/assembly-atlas.png) |
| 两次预移与 B 首抽图册 | [Second Key atlas](media/changed-key/assembly-atlas.png) |
| 群组设计零件尺寸目录 | [Piece catalog](media/paired-slide/piece-catalog.png) |
| 分解空间概览 | [Separated overview](media/paired-slide/exploded.png) |
| 正反装配影片，200 帧 / 16.667 秒 | [Paired Descent MP4](media/paired-slide/assembly.mp4) |
| 正反装配影片，232 帧 / 19.333 秒 | [Second Key MP4](media/changed-key/assembly.mp4) |
| 最终 MP4 解码复核 | [Paired contact sheet](media/paired-slide/film-contact.png) / [Second Key contact sheet](media/changed-key/film-contact.png) |
| V3 新设计图册与尺寸 | [Workshop atlas](evidence/v3/run/custom/media/assembly-atlas.png) / [Workshop catalog](evidence/v3/run/custom/media/piece-catalog.png) |
| V3 新正反影片，232 帧 / 19.333 秒 | [Workshop MP4](evidence/v3/run/custom/media/assembly.mp4) / [完整解码与关键帧](evidence/v3/run/custom/media/film-contact.png) |

影片为 1100×760、12 fps、H.264、无音轨。几何来自实际侵蚀网格，运动来自已验证的轨迹；视觉插值只沿认证过的直线段改变速度。分解概览是展示摆放，动作证明以编号图册/轨迹为准。海报使用真实 Blender Cycles CPU 渲染；图册与影片使用自有 NumPy 三角面 Z-buffer。它们是离线图形输出，不是照片或浏览器截图。静态图册可替代动画阅读。

## 复验与确定性重建

```bash
python3 -m unittest discover -v
python3 scripts/reproduce.py --out-dir reproduced
python3 scripts/reproduce.py --out-dir reproduced-media --render --video --blender
python3 scripts/reproduce_v3.py --out-dir reproduced-v3 --render --video --blender
python3 scripts/current_manifest.py verify
```

`reproduce.py` 要求空目录，运行测试，重新求解、验证、制造全部设计，并可重建媒体。`reproduce_v3.py` 要求全新目录，真实执行分段/连续矩阵、独立小图 oracle、新进程编辑/恢复路线、SIGINT/SIGTERM、OpenSCAD 与可选媒体。已有 V3 输出不会被脚本覆盖。

当前完整套件 **49 项通过**，保留了原 25 项数学/制造验证，又增加恢复语义和独立状态图检查，见 [integration-green.txt](evidence/v3/integration-green.txt)。独立新 oracle [graph_oracle.py](tests/graph_oracle.py) 不导入生产 BFS/Space/碰撞表；它使用显式体素集合，核对人工小图、入门完整图、群组完整图和首抽 1/2/3 图的全部发现顺序及动作。分段矩阵另外核对三套完整大图的状态、父链、工作计数与独立连续扫掠/反放，见 [search-matrix.json](evidence/v3/run/search-matrix.json)。

检查点是无损、固定 gzip 时间戳的 canonical JSON。实跑保存 38 份快照，最大 54,191 字节；同一冻结 payload 重复保存字节一致，但不同执行的实际时钟/加载统计不同，不承诺不同运行的 gzip SHA 相同。新图、源代码、当前证据与历史清单的关系见 [current-manifest.json](evidence/current-manifest.json)；审查报告、owner 报告和状态 metadata 排除在稳定源码摘要之外，避免互相引用形成循环。

三套冻结配方已经随包附带，无需再次做候选扫描。若要重走创作来源：

```bash
mkdir -p build
g++ -std=c++17 -O2 scripts/explore_partitions.cpp -o build/explore-partitions
build/explore-partitions 4 4 200000
python3 scripts/build_examples.py --out-dir rebuilt-examples
```

原生成器使用种子 15012026，区域生长确保每件面连通，按初始单件/群组可动性筛选。在本次 g++14.2 运行中，零基 trial 54567 达到停止条件，使用的候选是 trial 48619 的 `candidate-4-group-10.json`。这里的序号不代表搜索复杂度基准，也不表示每个候选都有完整解。生成器输出和冻结候选均在 evidence；不同 C++ 标准库的随机分布实现可能产生不同候选序列，以随附 JSON 为跨环境复验依据。

完整当前命令和证据见 [owner-report.md](docs/owner-report.md)，原设计/数据约定分别见 [design.md](docs/design.md) 和 [format.md](docs/format.md)，V3 先行冻结的风险/验证矩阵见 [design-v3.md](docs/design-v3.md)。历史独立初审、两次恢复与当前待复验状态列在 [iterations.md](docs/iterations.md)。作者验证不能替代新的独立审查。

## 参照与许可

创作者工作流参考 BurrTools 的装配/拆解区分、层级和反放；制造参数参考 Aaron Siegel 的 Puzzlecad 教程；严格递归条件参考 Song、Fu、Cohen-Or 的 *Recursive Interlocking Puzzles*。三者的一手材料实际阅读范围、差异和许可说明在 [references.md](docs/references.md)。这些材料支持建模与验证工作流的需求判断，不是市场调查。

本项目源码和三套原创几何使用 [MIT 许可](LICENSE)。没有复制 BurrTools/Puzzlecad 的源代码或第三方拼图模型，没有将既有搜索方法命名为新的研究算法，也没有声称达到上述工具/论文的规模或完整功能。
