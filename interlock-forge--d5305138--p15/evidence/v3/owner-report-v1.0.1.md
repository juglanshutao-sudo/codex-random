# P15 恢复版 V1 owner report

## 状态与结论

**Interlock Forge 1.0.1 已完成原高级 V1 的恢复，待独立 V2 创作/制造审查。** 项目仍为 `20261202-d5305138-P15`，目录 `interlock-forge--d5305138--p15/`，owner `/root/p15`，claim1138，类别 D。全部修改限定在本目录；未操作 Git、修改共享索引或派生代理。远端保存由根代理负责，本文不提供未经确认的提交号。

首次执行环境丢失，原未推送目录随之消失。本次先恢复设计契约与红测，然后重建源代码、真实重跑确定性生成器、冻结三套坐标、重算证书和网格、实际调用 OpenSCAD/Blender/FFmpeg，并重新构建和隔离安装软件包。所有当前成功日志都有本次实际运行来源；旧 hash 与测试数量只是恢复线索。本次重新计算的几何指纹恰好恢复为原三份值。

创作流程已贯通：`init / import / inspect / edit / revise / solve / compare / validate / export / mesh-check / render`。编辑支持增删/转移体素、创建/重命名零件、颜色、制造参数和目标；不合法事务保持原文件。配方、动作、媒体和制造清单内容绑定，能保存并重新打开。

## 当前数字结果

| 作品 | 首抽件 / 最短级别 | 完整层级 | 严格递归前缀 | 展开 / 发现状态 | 往返子步 | 闭合零件 |
|---|---|---|---:|---:|---:|---:|
| Apprentice Loop | A / 1 | 1.1.1 | 1 | 3 / 6 | 24 | 3 |
| Paired Descent | A / 2 | 2.1.1.1 | 0 | 47 / 287 | 32 | 4 |
| Second Key | B / 3 | 3.1.1.1 | 0 | 1172 / 5996 | 36 | 4 |

这些是默认边界下本次实际运行值，见 `evidence/recovery-verification.json`。全部完整路径经过独立连续扫掠和精确反放，合计11件制造网格均闭合、单表面分量、正体积且通过 binary STL 往返。

三套是不同首抽拆解级别，**不等同于三个不同的严格递归深度**。后两套初始没有单件可动方向，必须群组预移，因而严格前缀报告0。保留这一区别比用“递归”泛指所有拆解序列更准确。`first_key` 只约束本次选择的拆解首件；不承诺它是全局物理唯一首件。

Paired Descent 首次移动 A+C −Z1，随后 A +X4。Second Key 转移 `(0,0,0)` D→C，A+C 连续 −Z1两次，随后 B +Y5。显式占据集合独立 BFS 分别复核首抽 A1、A2、B3和B3；将 Paired Descent 限为单件移动时只访问初态1个状态、无后继。

## 实际命令与证据

以下命令均从项目根目录执行。红测的非零退出是预期证据，其余成功命令已实际完成。

| 命令 | 本次结果 | 文件 |
|---|---|---|
| `python3 -m unittest tests.test_core_risks -v`（生产模块恢复前） | ModuleNotFoundError 红测 | `evidence/recovery-v0-red.txt` |
| 同上（核心恢复后） | 3项通过 | `evidence/recovery-v0-core.txt` |
| `g++ -std=c++17 -O2 scripts/explore_partitions.cpp -o build/explore-partitions`；`build/explore-partitions 4 4 200000` | 实际扫描到零基trial54567；候选10来自48619 | `scripts/explore_partitions.cpp`、`evidence/recovery-candidate-scan.txt`、16份候选JSON |
| `python3 scripts/build_examples.py --out-dir examples --install-presets` | 三配方和完整解重新生成；hash与历史线索吻合 | `examples/*.json`、`interlock_forge/presets/`、`evidence/recovery-design-results.json` |
| `python3 -m unittest discover -v` | 首次完整25项6.244s；最终源代码25项5.953s，均通过 | `evidence/recovery-tests.txt`、`evidence/recovery-tests-final.txt` |
| `python3 scripts/verify_evidence.py` | 三套重新求解/验证/导出，独立oracle、边界与OpenSCAD往返通过 | `evidence/recovery-verification.json`、`independent-oracle.json`、`search-boundaries.json`、`scad-roundtrip.json` |
| `python3 -m interlock_forge render examples/paired-slide.json --solution examples/paired-slide.solution.json --out-dir media/paired-slide --video --blender` | Blender实体 + 图册/目录/分解图/海报 + 200帧MP4 | `evidence/recovery-render-paired-slide.txt`、`media/paired-slide/` |
| 同样的changed-key命令，带`--video --blender` | 第二次群组预移/B首抽，232帧MP4 | `evidence/recovery-render-changed-key.txt`、`media/changed-key/` |
| 同样的apprentice命令，仅`--blender` | 3件入门完整静态图组与Blender实体 | `evidence/recovery-render-apprentice.txt`、`media/apprentice/` |
| `python3 scripts/inspect_media.py` | 两部最终MP4各解码6个关键帧，实际看图 | `evidence/video-inspection.json`、`media/*/film-contact.png` |
| `python3 -m pip wheel --no-deps --no-build-isolation --wheel-dir evidence/wheel .` | 构建1.0.1 wheel，37410字节 | `evidence/recovery-wheel-build.txt`、`evidence/wheel/interlock_forge-1.0.1-py3-none-any.whl` |
| `python3 scripts/package_smoke.py` | 隔离安装路径断言、三随包设计solve/validate、export/mesh-check、state cap均通过；包成员与源码逐字节相同 | `evidence/package-smoke.json`、`recovery-wheel-install.txt` |
| `python3 scripts/reproduce.py --out-dir build/reproduce-check` | 文档提供的复验入口实际完成测试、三套求解/验证/导出 | `evidence/recovery-reproduce.txt`、`reproduction-results.json`、`reproduction-tests.txt` |

OpenSCAD 的具体实际命令：

```bash
openscad --export-format binstl -o evidence/scad-roundtrip-A.stl examples/exports/paired-slide/A.scad
```

回读A件为156三角面、80焊接顶点、Euler=2、0坏边/坏绕向/非流形顶点、1表面分量，体积16630.260587 mm³。与直接STL的边界和体积完全一致；记录的是OpenSCAD真实解析/导出，不是未执行的SCAD脚本。

实际环境版本见 `evidence/runtime.json`：Python3.12.16、g++14.2.0、NumPy2.3.5、Pillow13.0.0、Blender4.3.2、OpenSCAD2021.01、FFmpeg7.1.5。核心无第三方Python依赖；渲染为可选依赖。

## 关键实现边界

搜索枚举全部允许的真子群组，对共同行进取商；展开数和发现状态数分开硬限制。首件/顺序/严格直接关键件前缀是真实搜索条件。没有获得完整证书时结果始终是unknown。最短首抽独立求得，不通过补无用预移达到级别。完整路径总动作数最短与后续单阶段最短性没有混称。

验证器不调用生产搜索的差集碰撞表；以每个单位子步连续扫掠盒检查活动件之间正体积交叠，并独立验证分离平面、顺序、严格群组条件、完整拆解和反放。25项中包含端点无碰撞但中途穿透、删除群组中的C、伪造严格递归、错首件、未充分移除、陈旧配方、缺末步等反例。

制造按整件L∞侵蚀构造，内部共享面保留桥。解析两体素长方体和L形体积检查独立于网格实现；额外测试缺失面与两个独立闭合表面，避免仅看总三角面数或无向边计数。数字制造的默认12mm格距、0.12mm单面内退、0.24mm双面名义间隙均在清单和目录中明示。

当前审计保守要求单一表面分量，带封闭内腔造成多层表面的合法实体也会被拒绝；它不是一般任意三角汤自交求解器。正交生成流程与碰撞/路径证明限定于理想体素。没有旋转、斜向/非整数转向、摩擦/变形、实际打印、支撑规划或装配手感验收。

## 视觉与创作证据

已实际打开三套海报、三套动作图册、群组设计零件目录/分解图及两部最终MP4的contact sheet。统一相机保留两次预移后C的下探区域，关键件A/B与图例对应，反放回到初始装配。详细逐文件观察见 `docs/visual-review.md`。这是作者自查；根代理仍须分派独立创作/制造观察。

两部影片为1100×760、12fps、H.264/yuv420p、无音轨，时长16.666667秒与19.333333秒。影片每帧为真实网格的离线渲染；Blender实体为真实Cycles CPU输出。没有声称浏览器截图、实物照片或全帧人工观察。

调研的三项一手主参照及实际阅读范围在 `docs/references.md`；没有复制上游代码/模型/图像。来源支持的是创作者建模、验证和制造工作流的需求推断，不是市场调研。三套几何来自本项目确定性生成器和明确编辑，不是下载来的展示样例。

## 文件入口与当前指纹

主要软件文件：`model.py` 配方/原子编辑，`solver.py` BFS/级别，`validator.py` 独立扫掠/复装，`mesh.py` 整件侵蚀/拓扑，`exporter.py` 审计制造包，`cli.py` 完整命令，`render.py`/`blender_scene.py` 图像与影片。预设在包内，仓库不是运行必要依赖；实际安装烟测已验证。

| 配方 | 本次重新计算的 SHA-256 |
|---|---|
| apprentice | `9118851e4445fc872705b2b7ba8fd6fe555fac3abfa7cf99080eded1e4036f76` |
| paired-slide | `6520ac141e08c823c12dcfe548b26fac0e100790019d053bb87b30e570b999f2` |
| changed-key | `d2f57477a988217fc97523b65a658cd43bbf6b60a997c0476e431e567cba2c8f` |

当前wheel SHA-256为 `8cd2f6a754639c8faf8d46228b72dfb952be0dd97d7e99b3c0982953aaaf7435`。`evidence/source-manifest.json` 汇总当前源码/文档/配方/媒体/STL/wheel内容指纹；源目标的Git身份由根代理后续绑定，不在本报告中编造。

## V2 与实质 V3 建议

V2尚未独立审查，不写通过结论。优先检查：首抽与严格递归语义、群组必要性、最短值作用范围、制造连接与公差、完整改作流程、影片与轨迹一致性。

V3建议实现内容/搜索器版本绑定的可恢复BFS，保存frontier、parents、计数与空间/目标边界，让unknown预算耗尽后可以增量续跑。必须验证多批切分与连续运行得到相同路径/结论，拒绝陈旧、损坏或不兼容checkpoint，并以现有独立validator复验最终轨迹。V3尚未实现；将按独立复验事实调整优先级。
