# P08 负责人交接 — 冻结 V1.0.1

项目：`20261202-d5305138-P08`。路径：`wrench-fixture--d5305138--p08/`。负责人：`/root/p08`。类别：`C`。状态：**implemented_pending_review**。本报告记录恢复版完整 V0/V1；独立评审、V2 修复、V3 深化均未完成，不能把本报告当作独立通过结论。

## 1. 恢复事实与当前源

2026-12-02 执行环境替换后，原项目完整目录未从远端恢复，源代码、媒体与部分日志缺失。本负责人按同一任务继续重建。当前版本 1.0.1 是语义重建，不是字节一致恢复；旧 1.0.0 的测试数字只作恢复目标，未复制旧执行日志冒充当前验证。

当前所有 `evidence/` 执行和 `demo/` 图表均由本次环境中的代码重新生成。设计方案在恢复生产实现前记录于 `docs/design.md`，先行解析测试的实际失败/通过分别保存在 `evidence/recovery-v0-red.txt` 与 `recovery-v0-green.txt`。

作者局部源清单是 `evidence/source-manifest.json`，覆盖 19 个生产源码、测试、工具、示例及包配置文件。其 `source_set_sha256`：

`7558bd5fc93aaf893b5b9da4c56e14e86d6e221a36c103b8bfc4652adbb49bfd`

这不是 Git commit、项目 tree，也不代替独立审查要求的 `reviewed_source_sha256`。根代理负责 Git 冻结及远端保存；本负责人没有执行 Git 命令。最终交付文件摘要另见 `evidence/delivery-manifest.json`，分类已按登记写为单字母 C。

主设计规范摘要：

`3dc2874f188ea26ce58d93be1d631fa564fac9dd5bcc6ebedad12cfb308b1bb4`

## 2. 已实现的完整能力

| 约定范围 | 实际实现与入口 |
|---|---|
| 完整输入/持久化 | `model.py` 严格 JSON、单位转换、规范化法向、禁用/修改、原子保存及摘要；`init/validate/edit` CLI |
| 精确二维摩擦锥 LP | `solver.py` 每接触两个非负边系数，法向容量行，完整 Fx/Fy/Tz 平衡，最小全部法向之和 |
| 独立物理检查 | `verify.py` 标准库标量运算重算力、叉积、法向/切向、摩擦、容量、禁用、锥边重建，不复用 LP 矩阵 |
| 可信失败 | 单独求支持分离协向量，再从原始几何独立验证；没有通过证书时保留未验证/数值不确定 |
| 不混淆几何与容量 | 无限法向 force closure 独立字段；有限容量工况独立求解；容量/摩擦/几何放松诊断 |
| 外载荷容差 | 完整三维盒的所有不同顶点；共享 ρ 加各顶点独立分配；未知状态保留 unknown，失败需要证书 |
| 载荷倍率 | 完整 Fx/Fy/Tz 一起缩放的最大 α；边界分配独立检查 |
| 固定力矩力域 | 支持方向 LP + 已验证点的凸包，明确为可行内多边形；空/点/线段状态 |
| 方案工作流 | 一次分析全部工况，保存实际设计、参数编辑、禁用/恢复接触、公平比较、load/mu/cap 扫描 |
| 可用交付 | 可安装包、六个 CLI 子命令、README、MIT 许可、五个设计示例、SVG/PNG/CSV/JSON/Markdown |
| 真实阅读/需求证据 | 三份一手文档在恢复后重新打开阅读；详细观测与推断边界见 `docs/references.md` |

实际图形基于 `codex-designer` 的设计工作流，四种方向在设计文件中比较并选择暖色工程手册方案。四张最终 PNG 都实际打开；作者检查记录在 `docs/visual-check.md`。没有浏览器界面，也没有声称浏览器测试。

## 3. 当前实际执行结果

环境：Python **3.12.16**；NumPy **2.3.5**；SciPy **1.17.0**；Matplotlib **3.10.8**。所有命令从本项目目录执行。

| 命令/检查 | 当前真实结果与证据 |
|---|---|
| 先行 `python -m unittest discover -s tests -v` | 恢复模块前实际失败 `ModuleNotFoundError`；`evidence/recovery-v0-red.txt`。这不是数值算法失败。 |
| 核心实现后 5 项解析测试 | 全部通过；`evidence/recovery-v0-green.txt`。 |
| `python tools/v0_probe.py` | 06:28:50 UTC 新运行，冻结解析条件全部通过；`evidence/v0-results.json` 包含实际分配、证书、环境与设计摘要。 |
| `python -m unittest discover -s tests -v` | **26 tests，OK**，实际 5.003 s；`evidence/v1-tests.txt`。 |
| `python tools/reproduce.py` | 06:28:50–06:29:03 UTC，新运行 9 条 CLI 工作流全部 exit 0；包含单测与 V0 两个前置命令共 11 条原始子进程记录；`evidence/reproduce.json`。 |
| 保存重开 | `demo/design.resolved.json` 再分析到 `evidence/reopened/`，完整 `report.json` 对象与原报告相等，非只比名称或摘要。 |
| `python tools/check_package.py` | 06:34:03 UTC，实际 wheel build + target install exit 0；在 `out/` 中导入并断言模块来自 `out/package-check/`，再执行 validate exit 0；`evidence/package-check.json`。 |
| 四图实视 | 四张 PNG 使用 `view_image` 实际打开，布局/文字/单位/失败语义可读；`docs/visual-check.md`。 |
| 媒体结构检查 | 4 PNG 读取像素维度、4 SVG XML 实际解析、SHA-256 与大小记录在 `evidence/render-manifest.json`。结构检查不代替看图。 |

依赖已在当前运行环境安装；安装检查用了 `--no-deps --no-build-isolation`，没有假称在空白离线机器上拉取依赖。包安装目标与 build/egg-info 缓存被 `.gitignore` 排除，不应作为交付依赖打包。

### 九条实际 CLI 工作流

以下与 `tools/reproduce.py`/`evidence/reproduce.json` 一致：

```bash
python -m wrench_fixture analyze examples/bench_fixture.json --out demo --case drilling
python -m wrench_fixture analyze demo/design.resolved.json --out evidence/reopened --case drilling --no-render
python -m wrench_fixture analyze examples/opposed_jaws.json --out evidence/opposed-jaws --case lever_overload
python -m wrench_fixture analyze examples/single_contact.json --out evidence/single-contact --no-render
python -m wrench_fixture edit examples/bench_fixture.json --out examples/low_friction.json --name "Reduced-friction jaws" --mu left_jaw=0.2 --mu right_jaw=0.2
python -m wrench_fixture edit examples/bench_fixture.json --out examples/support_missing.json --name "Left support unavailable" --disable support_A
python -m wrench_fixture compare examples/bench_fixture.json examples/low_friction.json examples/support_missing.json --out demo/comparison
python -m wrench_fixture scan examples/opposed_jaws.json --case lift --parameter mu --contact left --values 0,0.1,0.2,0.25,0.3,0.5,0.75,1 --out demo/friction-scan
python -m wrench_fixture scan examples/bench_fixture.json --case drilling --parameter load --values 0,0.5,1,1.5,1.7,1.8,2 --out evidence/load-scan --no-render
```

测试还实际调用 `init`、`validate`、错误参数、`--require-feasible`、不同场景比较拒绝等路径。26 项不是单纯模板数量：其中含已平衡但违反摩擦的伪解、改写力分配、伪造/反转/零证书、真可行载荷不能被失败协向量否定、单位与坐标变换、近空截面数值状态和多次斜法向保存重开。一个 mock 只用于明确触发 solver unknown 的三态逻辑测试，不是用 mock 伪造物理成功。

## 4. 数值结果、反例与解释

### 四接触案例

数据来自当前 `demo/report.json`，全部为合成输入。

| 工况 | 名义状态 | 最小总法向 N | α | ρ | 原始整个容差盒 |
|---|---|---:|---:|---:|---|
| drilling | feasible | 98.7037037037 | 1.7029503176 | 6.8743723020 | feasible |
| milling | feasible | 128.0024968789 | 1.3272203890 | 1.7948968210 | feasible |
| uplift | feasible | 148.1481481481 | 1.0800000000 | 0.6374501992 | infeasible_certified |
| overturn | infeasible_certified | — | 0.4794704002 | 不适用 | infeasible_certified |

名义可行工况的最大绝对平衡残差为 **1.4210854715e−14 N** 和 **4.4408920985e−16 N·m**。这只是这些输入上的测量。overturn 证书 gap **0.8350000000000002**；输出保存完整独立校验而不是只写求解器 infeasible。

同一几何的无限法向 force closure 为 true，但有限容量可以失败。uplift 则证明 α>1 与名义可行仍不保证以名义值为中心的整个容差盒成立。图上的 Fx/Fy 框不会替代 Tz 容差检查。

### 独立解析双夹

接触位置 ±0.05 m，μ=0.5，每点法向容量 40 N。`(0,-20,0)` 的真实运行结果总法向 **40 N**、α **2**；半宽 `(0,2,0.1)` 的 ρ **5**。零外力矩截面是顶点 `(±40,0),(0,±40)` 的菱形，浮点面积 **3199.9999999999995 N²**。`(0,0,1)` 的左/右切向力分别为 +10/−10 N，约束了力矩符号。

负例 `(0,-30,0.8)`：仅按总摩擦容量 40 N 会误判；平衡要求左切向 23 N，超过 20 N 上限。独立证书协向量 `[-0.025,0.025,-0.5]`，目标投影 1.15、可达支持 1.0、gap **0.1499999999999999**，超过相应容差。该负例与图保留，不用全绿图隐藏失败。

## 5. 引用与真实需求

详细链接、实际阅读范围、文档观测/项目推断分离及素材许可说明见 `docs/references.md`。

1. [Modern Robotics 12.2.3 Force Closure](https://modernrobotics.northwestern.edu/nu-gm-book-resource/12-2-3-force-closure/)：读过正文/文字稿的正张成、几何判据与 squeeze 能力区别；用于几何力闭合与有限容量分离。
2. [Drake StaticFrictionConeConstraint](https://drake.mit.edu/doxygen_cxx/classdrake_1_1multibody_1_1_static_friction_cone_constraint.html)：读过官方类说明、公式、法向和扭矩约束边界；用于模型和独立几何检查。
3. [GraspIt! Grasp Quality](https://graspit-simulator.github.io/build/html/grasp_quality.html)：读过官方该章关于 GWS、投影、归一化力与实际力优化的内容；用于任务明确的力域和比较工作流。

三项均在当前恢复会话重新打开；不是只列任务书给出的链接。未复制外部代码/图片，未运行其软件。需求证据是官方教学/工程工作流，没有用户访谈、市场证明或外部硬件数据。

## 6. 未解决风险与适用边界

- **物理模型**：固定点接触、单个二维刚体、静摩擦，法向可自由选择但有上限。没有接触形成/几何自动推导、弹性、预紧路径、共享执行器、压力应力、3D 接触扭矩或动态滑移。轮廓仅作显示。
- **目标含义**：最小的是所有接触法向和，包括支撑；不能将其直接当作夹紧螺杆或气缸输出。
- **数值验证范围**：独立检查器复算物理可行性与支持分离，具有记录的尺度化容差；不使用有理数精确算术。病态尺度下可能返回未验证/数值不确定。
- **最优性边界**：最小法向、α 与 ρ 的最优上界仍依赖 HiGHS optimal 状态。验证了返回分配可行，但没有独立上界/双重最优性证书；README 已明确这一点。
- **鲁棒语义**：每个不确定载荷允许不同接触分配；不宣称一组固定控制力适应全部扰动，不包含材料/位置/摩擦系数的不确定性。
- **力域近似**：均匀方向支持点凸包是可行内多边形；当前无完整边界、Hausdorff 距离或面积误差界。固定 Tz 的二维图不能代表完整三维盒。
- **可视化密度**：默认示例实际检查；大量接触和比较行有展示压缩，完整 CSV/JSON 保留，不保证所有字体/极限密度布局。
- **验证环境**：无浏览器实测，无硬件或真实工件测量；没有进行 Windows/macOS 或所有依赖版本组合的运行保证。

## 7. 给独立评审与后续 V3 的建议

独立评审必须使用根代理即将固定的 commit/tree/source 摘要，不能绑定丢失的旧版本。先打开四张实际图，再读解释。建议重点攻击：符号/原点转换、无容量与有限容量区别、伪造分离证书、名义可行但盒失败、未知结果不升级、斜法向存档重开，以及修改设计后旧报告是否被错误采信。当前 V1 报告包含设计摘要，但尚无独立报告重放命令。

建议实质 V3：**支持函数力域自适应细化 + 独立误差/最优性界 + 设计与报告绑定的可重放检查**。价值是把“画出了可信内多边形”推进到“知道与真实边界还差多少，而且可独立复算”。需保留内/外界、支持查询和停止预算；在解析菱形、窄角非对称夹具、退化/空截面和被篡改记录上验证。应对误差目标未达到明确输出，不把均匀采样加密或文档变化冒充 V3。此能力当前尚未实现，等待独立评审与根代理后续安排。

V1 完整交接后本负责人释放并发槽，继续作为原作者负责真正的 V2/V3 修复与深化。
