# 遮挡帧修复台

从 C3D 选一枚失踪的光学标记、同体供体及校准帧，逐段审阅刚体填点的适用性。适合已经确定候选标记簇的动作捕捉后期人员。随附真实步态短片、人工遮挡副本及一次完整导出。

![右髂前上棘在三个遮挡区间的三轴轨迹、邻段误差及供体漂移](demo/selected/review.png)

图中第 80–94 帧即使供体间距稳定，邻近可见目标的预测误差 P95 仍达 22.49 mm。第 125–129 帧只剩两个供体。第 295–309 帧通过 8 mm 筛选，选中后与原始保留值比较，三维位置误差 RMSE 为 6.021 mm。

## 使用

需 Python 3.10+。在项目目录建立环境，首次安装依赖需联网。随附样本和后续分析可离线运行。

```bash
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python repair.py samples/masked.c3d --list
python repair.py samples/masked.c3d --target R.ASIS --donors L.ASIS R.PSIS L.PSIS --cal 0:44 --out inspection
python repair.py samples/masked.c3d --target R.ASIS --donors L.ASIS R.PSIS L.PSIS --cal 0:44 --tol 8 --select 295:309 --out selected-run
python verify.py
python experiment.py replay
```

所有帧号按 C3D 原始编号，两端都包含。先用 `--list` 查标记、频率和范围。审阅完成后用 `--select` 选择一个或多个完整的通过区间，每段重复一次选项。未选择时 TRC 仅转存原有轨迹。已存在的输出目录会触发错误，重跑请换目录名。可直接打开 [现成审阅记录](demo/selected/review.json)。

| 每次运行写入 | 用途 |
|---|---|
| review.png | 三轴实测与候选曲线、校准区域、区间决定和毫米证据 |
| patch.csv | 全部缺帧的帧号、候选 XYZ、供体数、边长漂移、邻段样本数与误差、可用性和实际选择 |
| refused.json | 被拒区间及理由 |
| selected.trc | 所有标记，单位 mm；仅将明确选中的区间写入。缺失坐标为空，时间从本文件首帧起算 |
| review.json | 输入哈希、目标、供体、校准窗、容差、原始首帧、采样率和决定，用于复开核查 |

导出是点轨迹 TRC。模拟通道和相机掩码需从原始 C3D 获取。查看 [演示补丁](demo/selected/patch.csv) 或 [逐窗实验记录](research/v0/windows.csv)。

## 计算与判读

读取 ezc3d 的点残差，负值、非有限残差及非有限坐标均视作缺失；零坐标可有效。支持 mm、cm、m，统一换算为 mm。校准至少需 3 帧目标与所选供体都有效，供体数至少 3。用第一帧可用的供体构型作参考，将校准帧反向刚性对齐，取供体与目标局部坐标的逐轴中位数。逐帧只使用可见供体，用行列式为正的 Kabsch 旋转估计目标。

| 输出理由 | 触发条件 |
|---|---|
| few_donors | 可用供体少于 3 个 |
| collinear | 参考或观测供体中心化后，第二与第一奇异值之比低于 0.03，或点重合 |
| donor_drift | 相对参考构型有任一对供体的边长变化超过容差 |
| insufficient_holdout | 前后各最多 15 帧，排除校准窗后，合计可检验帧少于 5 |
| holdout_error | 邻近可见目标上三维预测误差的 P95 超过容差 |

任一失败帧导致整个区间被拒。邻段误差衡量邻近时间内的表现，无法直接观测真正缺失的目标运动。相机标记交换、软组织共同移动等仍可能误导判断。CSV 对可计算但被拒的估计保留证据，其 selected 列为 False。

## 真实留出实验

一个 150 Hz 地面行走试次，四个骨盆标记轮流遮挡，四个固定起点，每种长度共 16 窗口。原始真值与拟合输入分离。表中两种全体 RMSE 使用同一组窗口；「接受」列只计算通过筛选的帧。逐帧误差按三维欧氏距离计算。

| 遮挡帧数 | 接受窗口 | 拒绝率 | 全体刚体 / 线性 RMSE (mm) | 接受刚体 / 线性 P95 (mm) |
|---:|---:|---:|---:|---:|
| 5 | 7/16 | 56.25% | 12.04 / 0.56 | 6.44 / 0.86 |
| 15 | 4/16 | 75.00% | 12.81 / 2.63 | 6.29 / 3.62 |
| 30 | 4/16 | 75.00% | 11.82 / 8.33 | 6.30 / 11.31 |

15 帧窗口的预设接受比例未达到一半。短窗中线性插值更准确；通过的 30 帧子集中刚体误差较低。三个时长使用相同起点，结论仅覆盖此次试验。演示第 295 帧的起点为展示通过情形另选，未进入预登记的效果统计。详见[预设门槛](research/protocol.md)、[逐帧结果](research/v0/errors.csv)和[分组指标](research/v0/summary.json)。

## 可对照的能力

2026-12-02 核查官方产品说明与开源读取示例。需求直接依据为商业工具已有手工供体选择、刚体与插值方式；据此推断操作者需要在本试次验证候选供体。未开展用户访谈。

| 参照与查看方式 | 直接观察 | 本项目与差距 |
|---|---|---|
| [Qualisys QTM Trajectory menu](https://docs.qualisys.com/qtm/content/qtm_user_interface/qtm_windows/trajectory_info_window_menu.htm)，读取在线章节 | Relational 要求选至少四条标记轨迹，另有插值方式 | 逐窗列出漂移、邻段误差、拒绝；没有交互式轨迹编辑 |
| [Vicon Nexus gap filling](https://www.vicon.com/support/faqs/what-gap-filling-algorithms-are-used-nexus-2/)，工单先期查阅；本次直接请求返回 403 | 工单记载手动刚体用三个供体，可选其他方法 | 可以用四个骨盆标记轮换留出，对同一真值比较线性基线；不接入 Nexus |
| [ezc3d](https://github.com/pyomeca/ezc3d)，读取 README 中 Python 数据例，实际用 1.7.2 重读 | 齐次坐标第四项为 1，残差在 meta_points | 从残差判缺并独立导出 TRC；只处理点轨迹 |
| [Fukuchi 数据 v6](https://doi.org/10.6084/m9.figshare.5722711.v6)，读取 API、模型 TRACKING_NAMES 和实测文件 | 双侧 ASIS 与 PSIS 为骨盆跟踪标记 | 一个真实试次可逐帧复算；不验证跨人群表现 |

## 样本与阶段

[samples/SOURCE.md](samples/SOURCE.md) 列有许可、原作者、更改与提取方式。原创代码 v1 按 MIT 许可。相关项目 pinjoint-score 编排二维纸偶关节；这里的输入为实测三维点，结果由真实保留值检验。
    
- **V0** 固定阈值与窗口，建立金标和真实遮挡回放，记录 48 个窗和 800 个逐帧误差。15 帧通过率 25%，保留负面结果。
- **V1** 补齐 C3D 选择、报告、显式选段 TRC 和拒绝清单。已运行 CLI，重读 374 行导出，核对 1,481 个未改动的标记帧及三个拒绝/接受状态；已打开审阅图。独立评审待补。当前主要局限是单次试验及阈值固定；邻窗合并值也可能掩盖单侧误差。
