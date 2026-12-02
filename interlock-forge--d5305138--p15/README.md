# 拆榫工坊 / Interlock Forge

**把连通体素拼件变成可重开的设计、可复核的群组拆解轨迹和带尺寸的制造模型。**

这里的工作单位是一份带内容指纹的 JSON 配方。你可以从原创拼图开始，转移体素、改变公差或首抽关键件，比较新旧方案，再导出 STL、SCAD、动作图册和正反装配影片。编辑、搜索、独立轨迹验证和制造网格检查都是实际执行的代码。

![Paired Descent](media/paired-slide/poster.png)

当前版本 **1.0.1，V1 已实现，待独立 V2 审查**。首次执行环境丢失后，本目录依据保留的设计和确定性生成器重建。这里的测试、网格、OpenSCAD/Blender 输出和影片均在恢复环境重新生成。旧日志没有作为当前证据使用。它是数字制造验证工具；尚未打印或测试实物配合。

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

本次实际调用的是 NumPy 2.3.5、Pillow 13.0.0、Blender 4.3.2、OpenSCAD 2021.01 和 FFmpeg 7.1.5。精确环境在 [runtime.json](evidence/runtime.json)。没有浏览器界面，也没有浏览器验收记录。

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
| `unknown` | 本次预算、位移/深度/群组限制或目标约束内没有取得完整证书；不推出全局无解 |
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

节点和已发现状态都有硬预算；时间在状态扩展间检查。`analyse` 分别运行完整拆解和首抽搜索，因此 `--seconds` 是每次搜索的时间预算。当前 V1 不保存未完成的 BFS 前沿；可恢复搜索是待审查后深化的 V3 候选。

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

本次共 **11 个零件**通过上述审计。OpenSCAD 实际执行 `SCAD → binary STL` 后，Paired Descent 的 A 件仍为一个封闭流形，体积 **16630.260587 mm³**，与直接导出的 STL 相同。日志及结构化结果见 [scad-roundtrip.json](evidence/scad-roundtrip.json)。这证明的是数字几何一致性；适用材料、打印方向、悬垂、收缩和实际间隙仍需制作验证。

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

影片为 1100×760、12 fps、H.264、无音轨。几何来自实际侵蚀网格，运动来自已验证的轨迹；视觉插值只沿认证过的直线段改变速度。分解概览是展示摆放，动作证明以编号图册/轨迹为准。海报使用真实 Blender Cycles CPU 渲染；图册与影片使用自有 NumPy 三角面 Z-buffer。它们是离线图形输出，不是照片或浏览器截图。静态图册可替代动画阅读。

## 复验与确定性重建

```bash
python3 -m unittest discover -v
python3 scripts/reproduce.py --out-dir reproduced
python3 scripts/reproduce.py --out-dir reproduced-media --render --video --blender
```

`reproduce.py` 要求空目录，运行测试，重新求解、验证、制造全部设计，并可重建媒体。恢复时实际 **25 项测试通过**，涵盖独立 oracle、扫掠/反放、严格前缀、预算、解析体积、表面拓扑、STL 往返及原子编辑的端到端流程，见 [recovery-tests.txt](evidence/recovery-tests.txt)。

三套冻结配方已经随包附带，无需再次做候选扫描。若要重走创作来源：

```bash
mkdir -p build
g++ -std=c++17 -O2 scripts/explore_partitions.cpp -o build/explore-partitions
build/explore-partitions 4 4 200000
python3 scripts/build_examples.py --out-dir rebuilt-examples
```

原生成器使用种子 15012026，区域生长确保每件面连通，按初始单件/群组可动性筛选。在本次 g++14.2 运行中，零基 trial 54567 达到停止条件，使用的候选是 trial 48619 的 `candidate-4-group-10.json`。这里的序号不代表搜索复杂度基准，也不表示每个候选都有完整解。生成器输出和冻结候选均在 evidence；不同 C++ 标准库的随机分布实现可能产生不同候选序列，以随附 JSON 为跨环境复验依据。

完整当前命令和证据见 [owner-report.md](docs/owner-report.md)，设计/数据约定分别见 [design.md](docs/design.md) 和 [format.md](docs/format.md)。尚未完成的独立 V2 审查与 V3 深化列在 [iterations.md](docs/iterations.md)。

## 参照与许可

创作者工作流参考 BurrTools 的装配/拆解区分、层级和反放；制造参数参考 Aaron Siegel 的 Puzzlecad 教程；严格递归条件参考 Song、Fu、Cohen-Or 的 *Recursive Interlocking Puzzles*。三者的一手材料实际阅读范围、差异和许可说明在 [references.md](docs/references.md)。这些材料支持建模与验证工作流的需求判断，不是市场调查。

本项目源码和三套原创几何使用 [MIT 许可](LICENSE)。没有复制 BurrTools/Puzzlecad 的源代码或第三方拼图模型，没有将既有搜索方法命名为新的研究算法，也没有声称达到上述工具/论文的规模或完整功能。
