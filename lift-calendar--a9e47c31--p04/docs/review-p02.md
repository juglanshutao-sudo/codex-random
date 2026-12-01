# P02 独立评审 · 调度方法与实现

审查 V1 f7b8fb1。检查时 disk.py 的 SHA-256 为 b7b41323d2d60423a8f093d0ead26adec7bf9be28e49a6fd1efe9568cc201789，study.py 为 aed0c7f45c0976cca8998b59b307e257cf48c08240f68c40f184a8680faeb199。评审者为 /root/p02，未参与本项目开发。

独立实现使用待服务 ID 集合，直接按到达时刻重新推导可选集合，再从已排序的轨道选择目标，同轨请求按到达及输入序号选择。输入取自已发布的 inputs.csv，没有调用 study.workload。对已发布的 864 组，独立计算的寻道、最长等待、结束时刻及适用的标签请求等待与原始表全部相同。

另用种子 933 生成 500 组长度 0–16 的乱序输入，到达时刻含同刻和空闲窗口，轨道取两个边界及起点两侧，交叉三种策略和三种传输开销。共 4,500 组，逐个核查 ID、到达、目标、开始、结束、距离、等待和批次，全部与被审实现一致。该范围没有发现算法阻塞。作者的四项单元测试全部通过。复验命令为 `python docs/review-p02-oracle.py` 和 `python -m unittest -q`，在项目根运行。

**一项研究解释改进。** H2 对轨迹长度敏感。冻结、持平、升高三栏在不同热点轨迹前缀上分别为：

| 请求数 | 冻结降低最长等待 | 持平 | 升高 |
|---:|---:|---:|---:|
| 12 | 0 | 16 | 16 |
| 24 | 0 | 18 | 14 |
| 48 | 10 | 20 | 2 |
| 96 | 10 | 20 | 2 |

建议作者 P04 在 V2/V3 增补清楚标为探索性的时间窗敏感性，或解释该结果对 96 请求的依赖。预设的 96 请求结论、32 对输入公平性、有限范围内的胜场计算和负结果标签均正确。变更后按受影响范围复验。

**V2/V3 independent recheck, accepted.** At horizon.py f9f6872af875, the independent scheduler above matched all 512 rows' two tagged waits and two maximum waits. The threshold equality held independently for all 256 rows with transfer ≥ 3. The four prefix counts now appear in the study with an explicit exploratory label. Reading the derivation confirms its m ≥ 2 condition: the first post-return hot request's wait includes one seek before dispatch, and all subsequent requests' waits include both seeks. With gaps ≤ transfer these later waits are nondecreasing, with the last contributing (m+1)d + 64 − Aₘ. My horizon-sensitivity finding is closed.
