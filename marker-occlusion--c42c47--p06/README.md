# 遮挡帧修复台

动作捕捉后期人员可指定一枚失踪标记、至少三枚同体供体及校准帧。程序按区间估计刚体轨迹，检查缺口前后两侧的证据，并让操作者决定哪些估计写入 TRC。

![R.ASIS 三轴、供体边长漂移和三个区间的实际选段结果](demo/v3-selected/review.png)

第 80–94 帧的供体仍可拟合，但邻段目标误差两侧都超限。第 125–129 帧缺少第三个供体。第 295–309 帧双侧通过，图中显示向 TRC 写入了 15 帧。打开[未选择版本的图](demo/v3-inspection/review.png)可查看同一候选的零写入工单。

## 从 C3D 到选段导出

需 Python 3.10+。首次安装依赖需联网。样本、计算和导出均可离线使用。在项目目录运行：

```bash
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python repair.py samples/masked.c3d --list
python repair.py samples/masked.c3d --target R.ASIS --donors L.ASIS R.PSIS L.PSIS --cal 0:44 --tol 8 --out inspection
python repair.py samples/masked.c3d --target R.ASIS --donors L.ASIS R.PSIS L.PSIS --cal 0:44 --tol 8 --select 295:309 --out selected-run
python verify.py
python experiment.py replay
```

帧号使用 C3D 原始编号，两端包含。先看 `--list` 显示的标签和范围。运行后打开图，按需以 `--select` 重复选择多个完整的通过区间。未选区间保留原先的缺失。输出目录必须为新路径。

| 文件 | 审阅用途 |
|---|---|
| [review.png](demo/v3-selected/review.png) | 三轴轨迹、供体边长漂移、每段帧号、通过状态、左右证据及主要拒绝理由。超过六段自动分页 |
| [patch.csv](demo/v3-selected/patch.csv) | 每个缺帧的候选 XYZ、实际选择、供体数、漂移、左右邻段数和 P95、全部拒绝理由 |
| [comparison.csv](demo/v3-selected/comparison.csv) | 在紧邻的同长度伪缺口上比较刚体与线性插值，记录可检验范围与 RMSE |
| [review.json](demo/v3-selected/review.json) / [refused.json](demo/v3-selected/refused.json) | 输入哈希、全部参数、左右支持、回放区间和拒绝清单 |
| [selected.trc](demo/v3-selected/selected.trc) | 全部标记的点轨迹，单位 mm，选择的区间写入。缺失坐标为空，时间从文件首帧起算 |

## 选段条件

读取 ezc3d 点残差。负值、非有限残差、非有限坐标均视作缺失；零坐标可有效。支持 mm、cm、m，转换为 mm。校准至少需三帧目标与所有选中供体均有效。将各校准帧用供体对齐到首个可用构型，取参考供体和目标局部坐标的逐轴中位数。每个缺失帧用当时可见的供体做无反射 Kabsch 刚体拟合。

| 拒绝理由 | 判定 |
|---|---|
| few_donors / collinear | 少于三个可见供体；或中心化供体的第二与第一奇异值比小于 0.03，或点重合 |
| donor_drift | 任一供体对的边长相对校准参考变化超过容差 |
| left_support / right_support | 对应一侧的 15 帧中，排除校准帧后，少于 5 帧同时具备有效目标和可拟合供体 |
| left_error / right_error | 该侧已知目标的三维预测误差 P95 超过容差 |

任一帧失败就拒绝整段。单侧证据保留用于诊断；需左右均充分才能选择，包括文件首尾。两侧汇总 n/P95 仍供与历史记录比较。供体共同移动、标记交换及软组织移动可能逃过这些检查。

**同长度线性对照。** 在缺口两侧各找一个与真实缺口等长的紧邻窗口，留出两端点用于线性插值。对同一组可见真值分别求刚体和线性三维 RMSE。端点、伪缺口与校准需分离，边界不足或观测缺失写明原因。例如 295–309 的左、右回放给出刚体 3.80 / 5.87 mm，线性 2.32 / 2.21 mm。这个刚体候选达到 8 mm 筛选条件，而邻段中线性更准确。回放提供比较证据，操作者的显式选择决定刚体补丁写入。

## 两个真实步态试次

两名受试者的各一次舒适速度地面行走，150 Hz。每个试次固定四个起点、四个骨盆标记、三种时长，共 96 窗、1,600 个逐帧对照。用前 45 帧校准，估计过程中隐藏原始目标。表中的胜场逐窗口比较三维 RMSE；最后两列报告通过子集上两种方法的 RMSE。

| 试次 | 遮挡长度 | 通过 / 全部 | 刚体胜 / 线性胜（全部窗） | 通过刚体 mm | 同窗线性 mm |
|---|---:|---:|---:|---:|---:|
| WBDS01 | 5 | 6/16 | 0 / 16 | 4.21 | 0.47 |
| WBDS01 | 15 | 4/16 | 1 / 15 | 4.94 | 2.20 |
| WBDS01 | 30 | 4/16 | 9 / 7 | 4.59 | 7.40 |
| WBDS02 | 5 | 2/16 | 0 / 16 | 3.14 | 0.34 |
| WBDS02 | 15 | 2/16 | 0 / 16 | 2.39 | 1.20 |
| WBDS02 | 30 | 2/16 | 4 / 12 | 1.93 | 6.20 |

两试次的 5 帧窗口里，线性插值在全部 32 窗占优。30 帧的 6 个通过窗里刚体都占优，剩余 26 窗被拒。固定起点在三个时长间复用，观察不能外推至其他速度、人群、设备或真实丢点机制。参见[第二试次前固定的方案](research/protocol-v3.md)、[逐窗及胜负](research/v3/windows.csv)、[逐帧真值误差](research/v3/errors.csv)和[含 P95 的分组汇总](research/v3/summary.json)。

## 阶段与独立评审

- **V0** 单试次、合并两侧的筛选、48 窗及 800 个逐帧对照。15 帧窗口通过 4/16，未达到预设的一半。冻结[先验](research/protocol.md)和[完整负结果](research/v0/summary.json)。当前 verify.py 对历史 48 项决定和 800 组逐帧误差逐一复算。
- **V1** 完成 CLI、TRC 导出和[冻结演示](demo/selected/review.png)。独立复核发现单侧 15 次也能通过，已选与未选两图哈希相同。[初审原文](reviews/product-initial.md)
- **V2** 重现上述两项，改为每侧独立计数与 P95。验证左右镜像缺证、两侧充足、校准重叠、单侧误差及首帧边界。图列出具体选段和拒绝原因；对零写入与 15 帧写入分别重读 TRC、比对 CSV，打开两份实际成图核对。选中样例与原始真值 RMSE 6.021 mm，其他 1,481 个标记帧逐一相等。
- **V3** 增加同长度、同目标的局部比较工单和第二名被试的独立试次，保留原始实验与旧导出。补丁仍需显式选择。两个样本均来自同一公开数据集，未开展现场操作者试验；模拟通道及相机掩码需从源 C3D 获取。

## 研究参照与来源

需求直接观察是现有动作捕捉软件让操作者选择供体及处理方法。由此推断，操作者有理由用自己的试次检查候选簇。未以用户访谈验证这一推断。

| 参照与查看方式 | 直接观察 | 本项目可核验的差异 |
|---|---|---|
| [Qualisys QTM trajectory menu](https://docs.qualisys.com/qtm/content/qtm_user_interface/qtm_windows/trajectory_info_window_menu.htm)，2026-12-02 阅读官方章节 | Relational 要求至少四条轨迹，另有插值方法 | 每侧独立报告 P95，另在同长已知窗口对照线性误差。无交互式轨迹编辑 |
| [Vicon Nexus gap filling](https://www.vicon.com/support/faqs/what-gap-filling-algorithms-are-used-nexus-2/)，工单先期查阅；2026-12-02 再请求返回 403 | 工单记载手工刚体用三个供体，可选其他方法 | 四点轮换遮挡后与同窗线性比较。未接入 Nexus |
| [ezc3d](https://github.com/pyomeca/ezc3d)，2026-12-02 读取 README、实际用 1.7.2 重读 | XYZ1 齐次第四维与独立的 meta_points 残差有不同含义 | 从残差判缺，保持 TRC 中全体未选坐标 |
| [Fukuchi 数据 v6](https://doi.org/10.6084/m9.figshare.5722711.v6)，2026-12-02/03 核对 API、模型和 C3D | 骨盆跟踪组为双侧 ASIS 与 PSIS | 两个真实试次可重放原始真值，无跨人群验证 |

[样本来源、许可和更改声明](samples/SOURCE.md)。原创代码 V3 采用 MIT 许可。近邻 pinjoint-score 通过二维约束编排纸偶动作，本项目使用已有三维测量恢复缺帧。

[V3 独立复验 · 初审与终验](reviews/acceptance.md) · [本批作品目录](../_lab/batches/20261202-c42c47b00d5e/report.md)
