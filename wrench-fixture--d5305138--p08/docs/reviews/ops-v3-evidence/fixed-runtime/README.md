# Wrench Fixture 1.1.1 · 夹持力域工作台

有限接触容量、精确二维摩擦锥 LP，以及可保存和独立复验的**自适应力域内外界**。当前 V3 已实现，状态保持 `implemented_pending_review`，等待根代理安排最终独立复核。原 V1 的工况求解、α/ρ、失败分离证书、编辑/扫描/比较流程和历史产物均保留。

![Adaptive force slice](v3/demo/edited/adaptive.png)

## 1.1.1 数值边界修复

极小的合法正容量继续受支持，未增加最小容量门槛。平方根的显示上界现在通过精确指数定位和整数平方根直接计算，避免先把精确平方转成浮点数而下溢、继而停滞。默认图对极小量显示明确的 N 倍率，正的距离界与外线段保持可见。

独立评审发现 `P08-OPS-V3-001` 后，作者实际保留了原触发 red → green；当前修复仍待原评审者复验关闭。详见 [根因、紧致上界证明与复现](v3/docs/ops-v3-001.md)。

## 新的完整工作流

从项目目录执行。安装方式仍为 `python -m pip install .`；也可在已有依赖的环境直接使用源码。

```bash
python -m wrench_fixture edit examples/bench_fixture.json --out out/edited.json --name "Offset jaw / revised capacity" --position-m left_jaw=-0.065,0.004 --normal left_jaw=1,0.08 --mu right_jaw=0.32 --cap support_A=105
python -m wrench_fixture refine out/edited.json --case drilling --out out/refined --budget 32 --tolerance 0.05
python -m wrench_fixture replay out/refined/design.resolved.json out/refined/certificate.json --out out/replayed.json
```

`--position-m CONTACT=X,Y` 始终使用米，独立于输入文件的位置单位；`--normal CONTACT=NX,NY` 指定向内方向并规范化保存。编辑后实际保存重开，新的报告绑定生效设计的 SHA-256。更改位置、法向、摩擦或容量后，旧证书会因设计不匹配被拒绝。

`refine` 固定所选工况的 Tz，计算 Fx/Fy 截面。默认最多 48 次支持查询、绝对距离目标 0.05 N；允许预算 1–128，距离目标可以为零。输出 `design.resolved.json`、`certificate.json`、`replay.json`、`samples.csv`、`bounds.csv`、`adaptive.svg` 和 `adaptive.png`。SVG 可直接用于打印。`--no-render` 跳过绘图。

独立检查还提供**仅标准库**的入口，不导入 NumPy、SciPy 或 Matplotlib，也不求解 LP：

```bash
python -m wrench_fixture.replay out/refined/design.resolved.json out/refined/certificate.json --out out/audit.json
```

| 状态/退出码 | 含义 |
|---|---|
| `refine`: `target_met`，退出 0 | 已证明这个力域内多边形的距离误差满足目标；**不表示某个名义载荷可行** |
| `refine`: `empty`，退出 0 | 指定外力矩在保存模型的精确可达区间之外 |
| `refine`: `budget_exhausted` / `stalled`，退出 3 | 保留可复验的包络；请求的误差目标尚未建立 |
| `replay`: 退出 0 | 数学证据与设计绑定通过；若原结果预算不足，其 `target_met` 仍为 false |
| `replay`: 退出 4 | 设计不匹配、证书篡改或算术断言失败 |
| 输入/文件错误，退出 2 | 不把非法输入当作物理不可行 |

要判断外载荷和三维容差盒，继续使用下方 `analyze` 工作流。力域精度、有限载荷能力和无限法向力闭合是三个不同问题。

## 界为何可复验

证书首先明确一个有限数学模型：把保存的 SI binary64 数值精确解释为有理数，然后精确计算摩擦边、力臂与每个接触三角形。法向已由原加载器用浮点数规范化；这里没有包住该规范化与实际测量误差。法向容量是原模型中两个锥边系数之和的上限。**严格包络只针对这个保存的生成元模型，不针对理想无限精度法向或真实硬件。** 报告导出法向模平方偏离 1 的数值。

每个接触的三个顶点是零力和两个达到法向容量的摩擦边。设顶点的接触力为 fᵢⱼ、力矩为 mᵢⱼ，所需总接触力矩 b=−Tz。对外力方向 u 和任意有理数 q，都有：

$$h_K(u)\le q b+\sum_i\max_j(-u^T f_{ij}-q m_{ij}).$$

HiGHS 提供一个近似 q 以加快寻找。程序随后考察有限个精确折点，找到可插值达到 b 的最大值接触面，重建精确可行分配，并证明该分配的支持值**等于上述上界**。即使浮点 LP 失败，有限折点回退仍可提供同样的算术证据；状态和成本如实保存。重放器不需要重做这项搜索，只检查提供的等式与容量。

已验证支持点的凸包 P 是内集，已验证支持半平面的交 Q 是外集，所以 `P ⊆ K ⊆ Q`。计算 Q 每个顶点到 P 的精确距离平方，最大值 E² 给出 `Hausdorff(K,P)² ≤ E²`；凸性将顶点上的界延伸到整个 Q。面积由内外多边形的精确面积夹住。终止比较使用有理数平方，显示的平方根朝外舍入。

生产代码用多边形裁剪和 monotone-chain 凸包；独立重放器用边界线交点和 gift-wrap 凸包，从原设计重新计算每个支持证书、每步历史、面积和最终距离。报告校验和只防意外混用，不是身份签名；测试会重新计算篡改后的校验和，再要求算术检查拒绝它。

完整推导与冻结矩阵见 [V3 design](v3/docs/design.md)。原始资料及实际阅读范围见 [V3 references](v3/docs/references.md)。这是已有凸优化方法在此有限模型上的实现，不宣称新算法。

## 固定矩阵的实际结果与代价

新增独立 oracle 枚举小规模接触三角形乘积的顶点和边，再与力矩平面求交；它不导入任何生产 LP、支撑或重放算法。固定 8 个案例、8/16/32 次预算，共 18 对、36 行结果；所有负面/中性结果都保留在 [study.csv](v3/evidence/study.csv)。

| 同一预算上限 | 原固定角采样最坏遗漏 | V3 内集实际最坏遗漏 | V3 可证明距离上界 |
|---|---:|---:|---:|
| 四接触，8 次 | 32.061 N | 6.255 N | 25.347 N，目标未达 |
| 四接触，16 次 | 6.022 N | 1.305 N | 2.741 N，目标未达 |
| 四接触，32 次 | 约 4.89e−11 N | 0 N，实际用 22 次 | 0 N |
| 薄旋转双夹，16 次 | 1.2 N | 0 N，实际用 10 次 | 约 1.35e−15 N |

这不是所有输入的速度/精度承诺。V3 的有理计算在四接触例子上更慢；构造与重放时间在 CSV 中分别记录，单次主机计时不作统计性能结论。也保留了一个必要的负结果：力矩双夹和薄旋转例在 8 次时，独立 oracle 已看出内集完整，V3 仍因外界未足够收紧而报告预算不足；不会借 oracle 结果伪造生产成功。

实际不良缩放案例使用 1e−12 m 力臂、1e12 N 容量和 1e−10 摩擦。HiGHS 的原始候选虽返回 optimal，某方向支持值与精确结果相差约 480 N。该差值并非未经可行性检查的“严格最优差距”；报告同时保存原始力矩/容量残差。V3 重建后用 10 次查询得到内外一致，独立检查通过。见 [bad-scaling.json](v3/evidence/bad-scaling.json)。

![Budget and cost comparison](v3/demo/study-comparison.png)

## 复现与存档

```bash
python -m unittest discover -s tests -v
python v3/reproduce.py
```

完整脚本在 `v3/` 内记录新证据，不覆盖原 `demo/` 与 V1 `evidence/`。当前 55 项测试包括原 26 项、21 项 V3 解析/边界/重放/CLI 检查，以及 8 项平方根/极小容量/默认渲染回归；实际最终执行记录见 [V3 reproduce.json](v3/evidence/reproduce.json)。脚本包括原 9 条 CLI 回归、13 条 V3 工作流、完整研究矩阵、3 个极小容量原触发探针、2 个默认渲染探针、实际 wheel 安装与 5 个安装副本调用。顶层记录共 34 条命令，其中探针脚本另保存 3 条有时限的 CLI 原始记录。

`v3/source-manifest.json` 仅绑定稳定代码/输入；`v3/artifact-manifest.json` 绑定输出产物。两者排除评审、可变元数据、运行日志与清单自身。原 `evidence/source-manifest.json` 和 `delivery-manifest.json` 是 1.0.1 的历史作者冻结清单，不是当前源摘要。最终完整文件字节由根代理的 Git tree 固定。

剩余范围仍包括真实材料/几何不确定性、共享执行器、弹性和动态接触；V1 的最小法向、α/ρ 最优上界仍由 HiGHS 状态支持，V3 仅升级固定力矩支持函数及多边形证据。没有浏览器或硬件验证。当前版本不能自称最终独立评审通过。

---

## 保留的 V1 全工作流与模型说明

二维刚体、固定接触、有限法向载荷的静力分析工具。输入接触位置、朝向、摩擦和容量，以及多组外力/外力矩，得到接触力分配、独立平衡复核、载荷倍率、完整外载荷容差盒余量、固定力矩力域、可复查的失败证据和图表。

**下面保留 V1 工作流和 1.0.1 历史验证说明；当前可执行版本为 1.1.1，新增 V3 能力见上方。** 执行环境更换后，本目录为语义重建版本，不宣称与丢失的 1.0.0 字节一致。`evidence/` 内的执行记录来自当前环境重新运行。本项目服务于机械教学与夹具方案初步分析；不模拟接触形成、弹性预紧或动态滑移，也不构成真实夹具的认证。

![Four-contact fixture](demo/workbench.png)

## 立即运行

需要 Python 3.10+、NumPy、SciPy、Matplotlib。当前实跑环境是 Python 3.12.16、NumPy 2.3.5、SciPy 1.17.0、Matplotlib 3.10.8。安装和命令都在本项目目录内执行；没有对其他项目目录的依赖。

```bash
python -m pip install .
wrench-fixture analyze examples/bench_fixture.json --out out --case drilling
```

已经安装依赖时，也可以直接从源码运行：

```bash
python -m wrench_fixture validate examples/bench_fixture.json
python -m wrench_fixture analyze examples/bench_fixture.json --out out --case drilling
```

打开 `out/workbench.svg` 或 `out/workbench.png` 查看图。`--case` 选择展示工况与力域截面，**所有工况仍会计算**。`--no-render` 跳过绘图；`--samples 128` 调整力域的支持方向数（允许 8–720，默认 64）。这是一套本地 CLI 与文件工作流，没有浏览器界面。

### 创建、编辑、保存与重开

```bash
python -m wrench_fixture init out/my_fixture.json
python -m wrench_fixture edit out/my_fixture.json --out out/edited.json --name "My edited fixture" --mu left=0.3 --cap right=60
python -m wrench_fixture analyze out/edited.json --out out/edited-analysis --case lift
python -m wrench_fixture analyze out/edited-analysis/design.resolved.json --out out/reopened --case lift
```

`init` 拒绝覆盖已有文件。`edit` 会保存规范 SI JSON，再实际重开检查设计摘要。`analyze` 保存实际生效的 `design.resolved.json`，包括命令行参数修改；输入源文件不会被参数修改。JSON 写入采用同目录临时文件与原子替换。输出目录内同名报告会覆盖，保留不同运行请用不同目录。

禁用/恢复接触和临时修改参数：

```bash
python -m wrench_fixture edit examples/bench_fixture.json --out out/missing.json --name "Left support unavailable" --disable support_A
python -m wrench_fixture edit out/missing.json --out out/restored.json --enable support_A
python -m wrench_fixture analyze examples/bench_fixture.json --out out/low-friction --mu left_jaw=0.2 --mu right_jaw=0.2
```

### 公平方案比较与参数扫描

```bash
python -m wrench_fixture compare examples/bench_fixture.json examples/low_friction.json examples/support_missing.json --out out/comparison
python -m wrench_fixture scan examples/opposed_jaws.json --case lift --parameter mu --contact left --values 0,0.1,0.2,0.25,0.3,0.5,0.75,1 --out out/friction-scan
python -m wrench_fixture scan examples/bench_fixture.json --case drilling --parameter load --values 0,0.5,1,1.5,1.7,1.8,2 --out out/load-scan
python -m wrench_fixture scan examples/opposed_jaws.json --case lift --parameter cap --contact left --values 0,10,20,30,40,60 --out out/cap-scan
```

比较接受 2–16 个名称不同的设计，要求工况 ID、SI 外载荷及容差半宽完全一致，否则拒绝比较。参数扫描接受 1–200 个互不重复的非负有限数。`load` 同时缩放 Fx、Fy、Tz；`mu` 与 `cap` 只修改指定接触。每个扫描点独立求解，失败点不连成可行曲线。图中 y=0 的红叉表示失败/未验证，并不表示需要零夹紧力。完整状态和证书保存在 JSON。

![Design comparison](demo/comparison/comparison.png)

![Friction scan](demo/friction-scan/scan.png)

## 设计文件、单位与符号

最小示例：

```json
{
  "schema_version": 1,
  "name": "Two-jaw fixture",
  "units": {"position": "mm", "force": "N", "moment": "N*m"},
  "reference_origin": [0, 0],
  "contacts": [
    {"id": "left", "position": [-50, 0], "normal": [1, 0], "mu": 0.5, "normal_cap": 40},
    {"id": "right", "position": [50, 0], "normal": [-1, 0], "mu": 0.5, "normal_cap": 40}
  ],
  "load_cases": [
    {"id": "lift", "wrench": [0, -20, 0], "tolerance": [0, 2, 0.1]}
  ]
}
```

| 字段 | 约定 |
|---|---|
| `position` / `reference_origin` | x 向右、y 向上；单位 `m` 或 `mm` |
| `normal` | 夹具作用到物体内部的法向；非零向量自动单位化 |
| `mu` | 非负静摩擦系数；0 表示无切向摩擦 |
| `normal_cap` | 该接触可用法向力上限，单位 N；0 表示不可用 |
| `enabled` | 可省略，默认为 true；false 的接触不能提供力 |
| `wrench` | `[Fx, Fy, Tz]`；输入的是作用于物体的外载荷 |
| `Tz` | 关于 `reference_origin`；逆时针为正 |
| `moment` | `N*m` 或 `N*mm`，与位置单位独立指定 |
| `tolerance` | `[Fx 半宽, Fy 半宽, Tz 半宽]`，非负；省略为零 |
| `outline` | 可选展示轮廓；不参与碰撞、接触形成或受力计算 |

支持 1–64 个接触、1–128 个工况。ID 使用 ASCII 字母开头，后续可含字母、数字、下划线、点或短横线；名称可含中文。重复 JSON 键、非有限数、布尔数值、未知字段、非法单位和零法向都会明确报错。存档统一为 m/N/N*m；摘要基于规范设计 JSON。改变参考原点时必须同步换算外力矩，程序不会猜测原外力的施加点。

## 数学模型与结果含义

对第 i 个接触，单位法向为 nᵢ，单位切向为 tᵢ=(-nᵢᵧ,nᵢₓ)，摩擦锥的两个边为 dᵢ⁻=nᵢ−μᵢtᵢ、dᵢ⁺=nᵢ+μᵢtᵢ。令非负系数 λᵢ⁻、λᵢ⁺ 的单位为 N：

$$f_i=\lambda_i^-d_i^-+\lambda_i^+d_i^+,\qquad N_i=\lambda_i^-+\lambda_i^+,\qquad 0\le N_i\le C_i.$$

二维 Coulomb 摩擦锥由这两个边**精确表示**，不需要把圆锥近似为多边形；这不意味着绘制出来的全局力域边界也是精确完整的。令 rᵢ 为相对于参考原点的接触位置，接触扳手为 `(fₓ,fᵧ,rₓfᵧ−rᵧfₓ)`。LP 求解：

$$\min \sum_iN_i,\qquad \sum_i(f_{ix},f_{iy},r_{ix}f_{iy}-r_{iy}f_{ix})=-w_{external}.$$

目标是**全部接触法向力之和**，包括支撑反力，不等同于夹紧执行器、螺杆或液压缸输出。没有建模机械传动、共用执行器约束或预紧刚度。

### 可行性与独立检查

`solver.py` 使用 SciPy/HiGHS 计算候选解，`verify.py` 只用标准库标量几何直接重新计算：

- Fx/Fy 平衡与关于保存原点的叉积力矩平衡；
- 法向非负、`abs(tangent) <= mu * normal`、有限法向容量；
- 禁用/零容量接触的零力；
- 导出锥边系数非负及其对导出力的重建。

独立检查器不复用 LP 扳手矩阵。每个结果导出力和力矩各自的尺度化容差、残差与接触检查；LP 成功但检查失败会成为数值不确定，不能报告可行。该复核证明的是报告精度范围内的物理可行性；最优目标值和 α/ρ 的上界仍依赖 HiGHS 的最优状态，V1 没有独立最优性证书。

### 不可行证书与限制分类

只有检查到以下严格分离不等式大于记录的数值容差，才输出 `infeasible_certified`：

$$(-w_{external})\cdot y > \sum_i C_i\max(0,\,g_i^-\cdot y,\,g_i^+\cdot y).$$

其中 g 是每单位法向锥边产生的接触扳手。右侧是有限接触容量集合在协向量 y 方向上的可达支持值。证书保存 y、单位、每项支持值、目标投影、gap 和容差；独立检查器从原始几何重算它们。y 本身来自第二个 LP，但检查不依赖该 LP 的矩阵或声称的 `verified` 标志。这是浮点数值证书，不是有理数精确证明。伪造、反向和零协向量均有真实负例测试。

求解器称不可行但分离证据无法通过时，保留 `solver_infeasible_unverified`；其余未通过数值检查的结果保留 `numerical_uncertainty`。未知不被转换成已证不可行。

在已经确认失败后，可输出诊断标签：放开法向容量后可行是 `normal_cap_limited`；放开切向摩擦限制后可行是 `friction_cone_limited`；否则归为 `geometry_or_unilateral_normal_limited`。它们是模型放松诊断，不是唯一物理失效原因或实际滑移预测。

### 三种不同的余量

| 输出 | 实际问题 | 必须注意 |
|---|---|---|
| Unlimited-force closure | 可用接触锥扳手是否正张成三维 `(Fx,Fy,Tz)` 空间 | 数值秩+严格正零向量；忽略正容量的具体大小，不能据此宣称有限载荷可行 |
| Wrench multiplier α | 最大 α≥0，使完整 `α w` 可平衡 | 力与力矩一起缩放；零外载荷为无界；不是认证安全系数 |
| Box multiplier ρ | 保持名义 w 不变，同步缩放三个容差半宽 | 每个不确定实现允许不同接触力分配；不是一组固定力覆盖所有扰动 |

完整三维容差盒枚举所有不同顶点，最多 8 个。线性可行接触集合是凸集，若全部顶点都有已验证分配，盒内每一点都有可行分配。若有已证不可行顶点，整个盒不满足；若顶点未能验证且没有已证失败，盒状态是 `unverified`。零半宽方向不制造重复顶点。ρ 的 LP 使用共享倍率和每顶点独立的接触变量，并验证返回的顶点分配。

### 固定力矩力域

主图固定选定工况的外部 Tz，在 Fx/Fy 平面求多个方向上的支持最大点，然后取凸包。每个点都附有独立可行性复核，凸包是**可行内多边形**；没有声称 64 个方向已发现所有顶点，也没有给出面积或距离误差界。空截面和点/线段退化情况单独处理。图中的虚线框只展示 Fx/Fy 半宽，完整的 Tz 容差另由三维盒检查决定。这是 `analyze` 保留的 V1 语义；新增 `refine` 已实现下述独立可复验的有理数内外界，原 `analyze` 不被悄悄改成另一种算法。

## 实际重跑的结果

以下来自 `evidence/reproduce.json` 所记录的 2026-12-02 06:28:50–06:29:03 UTC 新执行，源结果为 `demo/report.json`。四接触案例是合成教学数据，不是测量结果。

| 工况 | 名义状态 | 最小总法向 N | α | ρ | 整个原始容差盒 |
|---|---|---:|---:|---:|---|
| drilling | 可行 | 98.703704 | 1.702950 | 6.874372 | 可行 |
| milling | 可行 | 128.002497 | 1.327220 | 1.794897 | 可行 |
| uplift | 可行 | 148.148148 | 1.080000 | 0.637450 | 已证失败 |
| overturn | 已证不可行 | — | 0.479470 | — | 已证失败 |

这四个工况共享同一套具有无限法向力闭合性质的接触几何。uplift 展示了“名义可行，但给定容差盒不可行”；overturn 展示了“力闭合，但有限容量不可行”。名义可行工况最大绝对平衡残差为 1.42×10⁻¹⁴ N、4.44×10⁻¹⁶ N·m，针对这些实际输入，不推广成全输入误差保证。

解析双夹基准：两点位于 ±0.05 m，μ=0.5，每点容量 40 N。外载荷 `(0,-20,0)` 的最小总法向为 40 N、α=2；半宽 `(0,2,0.1)` 的 ρ=5；零外力矩力域面积 3200 N²（浮点输出 3199.9999999999995）。正 1 N·m 外力矩得到左侧向上 10 N、右侧向下 10 N，直接约束了力矩符号。

更有意义的失败例是 `(0,-30,0.8)`：虽然总摩擦容量 40 N 大于向下的 30 N，但平衡要求左侧切向 23 N，超过该点 20 N 上限。新运行导出的协向量 `[-0.025, 0.025, -0.5]` 给出目标投影 1.15、可达支持值 1.0、正 gap 0.15，独立检查通过。

![Certified moment and capacity failure](evidence/opposed-jaws/workbench.png)

## 输出、退出码与复现

| 文件 | 用途 |
|---|---|
| `design.resolved.json` | 本次生效的完整 SI 设计，可直接重开 |
| `report.json` | 软件版本、设计摘要、全部分配/检查/证书、盒顶点、倍率、力域支持样本 |
| `summary.csv` | 全工况状态、总法向、α/ρ、容差盒状态、残差与限制标签 |
| `contacts.csv` | 各工况实际可行的接触力、法向/切向、容量利用率 |
| `force-domain.csv` | 支持方向、点坐标、支持值与检查结果 |
| `workbench.svg` / `.png` | 可缩放图与快速预览 |
| `comparison.*` / `scan.*` | 对比/扫描图和完整机器可读数据 |

`contacts.csv` 不为不可行工况伪造接触力，相关证书请读 `report.json`。无界或不适用数值用 JSON `null` 与明确状态一起表达，不输出非标准 NaN/Infinity。图对大量接触/比较行做标注压缩，完整数据保留在 CSV/JSON。

退出码：0 = 正常完成（可包含有证书的失败案例）；2 = 输入或文件错误；3 = 数值结果尚未完整验证；4 = `analyze --require-feasible` 下至少一个名义工况不可行。`--require-feasible` 只筛名义工况，不要求整个容差盒可行；自动流程若需要鲁棒条件，请检查 `requested_box_status`。数值不确定退出 3 优先于 4。

```bash
python tools/v0_probe.py
python -m unittest discover -s tests -v
python tools/reproduce.py
python tools/check_package.py
```

`reproduce.py` 重新生成 V0 原始数据、单元测试日志、9 条 CLI 流程、四张图与演示报告，并比较保存重开前后的完整报告。`check_package.py` 构建安装到忽略的 `out/package-check/`，在源目录之外确认导入确实来自安装位置并实际验证设计。安装验证使用已经存在的依赖，不声称离线自动安装了依赖。

当前 **26 项 unittest 通过**，包括解析真值、单位/坐标系不变性、平衡但违反摩擦的伪解、假证书、空/退化截面、禁用全部接触、输入错误、参数编辑重开、CLI 退出码、公平比较和未知盒状态。`evidence/recovery-v0-red.txt` 是恢复时模块缺失的真实失败；该红灯不是数值反例，实质反例记录在 `evidence/v0-results.json`。

## 来源、设计与交接

一手阅读包括 [Modern Robotics 的 Force Closure 课程](https://modernrobotics.northwestern.edu/nu-gm-book-resource/12-2-3-force-closure/)、[Drake 的 StaticFrictionConeConstraint 官方接口](https://drake.mit.edu/doxygen_cxx/classdrake_1_1multibody_1_1_static_friction_cone_constraint.html)、[GraspIt! 官方 Grasp Quality 手册](https://graspit-simulator.github.io/build/html/grasp_quality.html)。具体读到什么、需求推断和差异见 [references.md](docs/references.md)。这些资料支持教学/预分析需求，未进行用户访谈或市场验证；也没有运行 Drake、GraspIt! 或真实硬件。

- [设计冻结与 V0 协议](docs/design.md)
- [阶段记录与待办](docs/iterations.md)
- [四图实际检查](docs/visual-check.md)
- [完整负责人交接报告](docs/owner-report.md)
- [独立评审状态](docs/reviews/README.md)

代码采用 MIT 许可；原始图由本项目的 Matplotlib 代码生成。使用者需自行选择和验证适合真实材料、几何与执行器的输入。有限刚体静态模型不能回答压强、接触面积、变形、稳定性、夹紧顺序或动态冲击问题。
