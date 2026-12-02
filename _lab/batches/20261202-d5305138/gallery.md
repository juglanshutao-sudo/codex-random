# 自主研发实验室 · 20261202-d5305138

16 个独立项目，六类载体。项目事实以各目录的 project.json、源码和独立评审为准；登记、实现、审查、远端保存分别记录。

[批次说明](plan.md) · [登记回执](coordination-receipt.json) · [原始任务约定](briefs/COMMON.md)

| 槽位 | 作品 / 类别 | 独特机制 | 当前事实 |
|---|---|---|---|
| P01 | [桥路比值量测](../../../bridge-ratio--d5305138--p01/) / F | 以公共潜变量构造相关电压误差，比较完整协方差一阶GUM与自适应MC非线性反演区间及独立积分参考 | implemented_pending_review |
| P02 | [平方根观测器](../../../sqrt-observer--d5305138--p02/) / F | QR平方根Kalman与相同物理无量纲缩放的Joseph滤波对照，分别量化状态与协方差舍入误差 | implemented_pending_review |
| P03 | [闭链约束台](../../../constraint-rig--d5305138--p03/) / F | 笛卡尔四杆RATTLE位置速度约束与RK4双投影，独立约化坐标参考分离长度残差与轨迹误差 | implemented_pending_review |
| P04 | [奇异位形走线](../../../singularity-route--d5305138--p04/) / F | 3R机械臂在相同速度限下的自适应DLS与经独立校准固定DLS和伪逆对照，在留出轨迹评价平滑误差交换 | implemented_pending_review |
| P05 | [周转器材台](../../../asset-turn--d5305138--p05/) / C | 按序列号与套件计算含清洁周转的预约区间，事务化借出/部分归还/维修隔离及候补重新分配 | implemented_pending_review |
| P06 | [班表修复器](../../../roster-repair--d5305138--p06/) / C | 多日带岗位资格、可用性、休息与连续班约束的排班，先最小改动既定排班再优化公平，并保留不可行约束见证 | implemented_pending_review |
| P07 | [孔板排布册](../../../plate-layout--d5305138--p07/) / C | 对多处理组和重复样本做固定种子的行列平衡分配，控制空白对照位置及相邻同组，给出随机化审计与可追溯孔位 | 已登记，尚未交付 |
| P08 | [夹持力域工作台](../../../wrench-fixture--d5305138--p08/) / C | 把二维摩擦锥边界与接触力臂组成扳手矩阵，在法向载荷上限下求静力可行及最小夹紧量，输出平衡残差与不可行证据 | 已登记，尚未交付 |
| P09 | [有序信使](../../../window-courier--d5305138--p09/) / G | 有限序号Selective Repeat窗口协议在有损、乱序、复制链路重传与ACK，保持接收去重和连续交付，生成可重放故障见证 | 已登记，尚未交付 |
| P10 | [借用路径镜](../../../borrow-lens--d5305138--p10/) / G | 在自定义控制流IR上推导资源move/共享与可变借用的活跃区间和路径，输出冲突位置及可重放的生命周期见证 | 已登记，尚未交付 |
| P11 | [内容边界快照](../../../boundary-vault--d5305138--p11/) / G | FastCDC内容定义分块与不可变内容寻址，把多版本目录快照原子发布并验证重组校验、损坏定位和受控恢复 | 已登记，尚未交付 |
| P12 | [并发历史证词](../../../history-witness--d5305138--p12/) / G | 将有调用和响应时间的并发操作按实时偏序约束做线性化搜索，以状态记忆化和合法分区产出顺序证人、反例或unknown | 已登记，尚未交付 |
| P13 | [闭馆之后](../../../shutterwatch--d5305138--p13/) / B | 视锥照明与材质加权声音传播驱动局部证据警戒状态机，在完整原创终端潜行战役中改变巡逻、协作调查和撤离 | 已登记，尚未交付 |
| P14 | [纸偶动作谱](../../../pinjoint-score--d5305138--p14/) / D | 用受角限和接触锁定的二维链IK求解末端关键帧，逐帧插值任务空间与关节状态，导出保持身体结构的矢量动画 | 已登记，尚未交付 |
| P15 | [拆榫工坊](../../../interlock-forge--d5305138--p15/) / D | 编辑连通体素拼件并对群组轴向平移做配置空间拆解搜索，以关键件及递归拆解目标产生制造网格和完整装配轨迹 | 已登记，尚未交付 |
| P16 | [潮痕三联](../../../vorticity-triptych--d5305138--p16/) / A | 由事件谱控制染料与障碍，在自平流和压力投影的自演化二维不可压流场中编排三章影像及同配方三联印作 | 已登记，尚未交付 |

## P01 · 桥路比值量测

以公共潜变量构造相关电压误差，比较完整协方差一阶GUM与自适应MC非线性反演区间及独立积分参考

状态：**implemented_pending_review**。

运行：在 `bridge-ratio--d5305138--p01` 目录执行：

```sh
python -m bridge_ratio case examples/divider.json --out run
```

[源码与说明](../../../bridge-ratio--d5305138--p01/README.md) · [项目事实](../../../bridge-ratio--d5305138--p01/project.json)
[独立审查](../../../bridge-ratio--d5305138--p01/docs/reviews/README.md)
[演示 / 实际输出](../../../bridge-ratio--d5305138--p01/evidence/study/map.png)

## P02 · 平方根观测器

QR平方根Kalman与相同物理无量纲缩放的Joseph滤波对照，分别量化状态与协方差舍入误差

状态：**implemented_pending_review**。

运行：在 `sqrt-observer--d5305138--p02` 目录执行：

```sh
python -m sqrt_observer run examples/model.json examples/observations.csv --dtype float32
```

[源码与说明](../../../sqrt-observer--d5305138--p02/README.md) · [项目事实](../../../sqrt-observer--d5305138--p02/project.json)
[独立审查](../../../sqrt-observer--d5305138--p02/docs/reviews/README.md)
[演示 / 实际输出](../../../sqrt-observer--d5305138--p02/evidence/study/errors.png)

## P03 · 闭链约束台

笛卡尔四杆RATTLE位置速度约束与RK4双投影，独立约化坐标参考分离长度残差与轨迹误差

状态：**implemented_pending_review**。

运行：在 `constraint-rig--d5305138--p03` 目录执行：

```sh
python -m constraint_rig simulate examples/rig.json --method rattle
```

[源码与说明](../../../constraint-rig--d5305138--p03/README.md) · [项目事实](../../../constraint-rig--d5305138--p03/project.json)
[独立审查](../../../constraint-rig--d5305138--p03/docs/reviews/README.md)
[演示 / 实际输出](../../../constraint-rig--d5305138--p03/evidence/motion.gif)

## P04 · 奇异位形走线

3R机械臂在相同速度限下的自适应DLS与经独立校准固定DLS和伪逆对照，在留出轨迹评价平滑误差交换

状态：**implemented_pending_review**。

运行：在 `singularity-route--d5305138--p04` 目录执行：

```sh
python -m singularity_route track examples/arm.json examples/path.csv --method adaptive-dls
```

[源码与说明](../../../singularity-route--d5305138--p04/README.md) · [项目事实](../../../singularity-route--d5305138--p04/project.json)
[独立审查](../../../singularity-route--d5305138--p04/docs/reviews/README.md)
[演示 / 实际输出](../../../singularity-route--d5305138--p04/evidence/demo/replay.svg)

## P05 · 周转器材台

按序列号与套件计算含清洁周转的预约区间，事务化借出/部分归还/维修隔离及候补重新分配

状态：**implemented_pending_review**。

运行：在 `asset-turn--d5305138--p05` 目录执行：

```sh
python desk.py --help
```

[源码与说明](../../../asset-turn--d5305138--p05/README.md) · [项目事实](../../../asset-turn--d5305138--p05/project.json)
[独立审查](../../../asset-turn--d5305138--p05/docs/reviews/README.md)
[演示 / 实际输出](../../../asset-turn--d5305138--p05/examples/demo.py)

## P06 · 班表修复器

多日带岗位资格、可用性、休息与连续班约束的排班，先最小改动既定排班再优化公平，并保留不可行约束见证

状态：**implemented_pending_review**。

运行：在 `roster-repair--d5305138--p06` 目录执行：

```sh
python3 cli.py solve examples/club-week.json week
```

[源码与说明](../../../roster-repair--d5305138--p06/README.md) · [项目事实](../../../roster-repair--d5305138--p06/project.json)
[独立审查](../../../roster-repair--d5305138--p06/docs/reviews/README.md)
[演示 / 实际输出](../../../roster-repair--d5305138--p06/evidence/illness/brief.txt)

## P07 · 孔板排布册

对多处理组和重复样本做固定种子的行列平衡分配，控制空白对照位置及相邻同组，给出随机化审计与可追溯孔位

状态：**已登记，尚未交付**。

[源码与说明](../../../plate-layout--d5305138--p07/README.md) · [项目事实](../../../plate-layout--d5305138--p07/project.json)

## P08 · 夹持力域工作台

把二维摩擦锥边界与接触力臂组成扳手矩阵，在法向载荷上限下求静力可行及最小夹紧量，输出平衡残差与不可行证据

状态：**已登记，尚未交付**。

[源码与说明](../../../wrench-fixture--d5305138--p08/README.md) · [项目事实](../../../wrench-fixture--d5305138--p08/project.json)

## P09 · 有序信使

有限序号Selective Repeat窗口协议在有损、乱序、复制链路重传与ACK，保持接收去重和连续交付，生成可重放故障见证

状态：**已登记，尚未交付**。

[源码与说明](../../../window-courier--d5305138--p09/README.md) · [项目事实](../../../window-courier--d5305138--p09/project.json)

## P10 · 借用路径镜

在自定义控制流IR上推导资源move/共享与可变借用的活跃区间和路径，输出冲突位置及可重放的生命周期见证

状态：**已登记，尚未交付**。

[源码与说明](../../../borrow-lens--d5305138--p10/README.md) · [项目事实](../../../borrow-lens--d5305138--p10/project.json)

## P11 · 内容边界快照

FastCDC内容定义分块与不可变内容寻址，把多版本目录快照原子发布并验证重组校验、损坏定位和受控恢复

状态：**已登记，尚未交付**。

[源码与说明](../../../boundary-vault--d5305138--p11/README.md) · [项目事实](../../../boundary-vault--d5305138--p11/project.json)

## P12 · 并发历史证词

将有调用和响应时间的并发操作按实时偏序约束做线性化搜索，以状态记忆化和合法分区产出顺序证人、反例或unknown

状态：**已登记，尚未交付**。

[源码与说明](../../../history-witness--d5305138--p12/README.md) · [项目事实](../../../history-witness--d5305138--p12/project.json)

## P13 · 闭馆之后

视锥照明与材质加权声音传播驱动局部证据警戒状态机，在完整原创终端潜行战役中改变巡逻、协作调查和撤离

状态：**已登记，尚未交付**。

[源码与说明](../../../shutterwatch--d5305138--p13/README.md) · [项目事实](../../../shutterwatch--d5305138--p13/project.json)

## P14 · 纸偶动作谱

用受角限和接触锁定的二维链IK求解末端关键帧，逐帧插值任务空间与关节状态，导出保持身体结构的矢量动画

状态：**已登记，尚未交付**。

[源码与说明](../../../pinjoint-score--d5305138--p14/README.md) · [项目事实](../../../pinjoint-score--d5305138--p14/project.json)

## P15 · 拆榫工坊

编辑连通体素拼件并对群组轴向平移做配置空间拆解搜索，以关键件及递归拆解目标产生制造网格和完整装配轨迹

状态：**已登记，尚未交付**。

[源码与说明](../../../interlock-forge--d5305138--p15/README.md) · [项目事实](../../../interlock-forge--d5305138--p15/project.json)

## P16 · 潮痕三联

由事件谱控制染料与障碍，在自平流和压力投影的自演化二维不可压流场中编排三章影像及同配方三联印作

状态：**已登记，尚未交付**。

[源码与说明](../../../vorticity-triptych--d5305138--p16/README.md) · [项目事实](../../../vorticity-triptych--d5305138--p16/project.json)
