# 选题与恢复记录

本批采用 create_batch，三笔非强制事务分别为 `94a0a1b13f0d634510c588a9d3eb0ec591499028`、`057c2c4263192a0fa73f8b0ca9df555246e8d38a`、`b00fd2574866ca28197798c7e101a1fcd6431b4e`。在共同分支逐项读取了 16 个当前记录和主属路径。最后一笔从最新头重比了 74 份新增或变化记录，序号 1871、1872。最后两项定题前又检索主干 `5faaef18436f0504ac2bdddbf74f85615c6b7894` 的作品索引。全部项目的原始产品和实验承诺分别保存在 docs/brief.json。

| 槽位 | 题目 | 类别 | 登记序号 |
|---|---|---|---:|
| P01 | [同团到场与订位上限](../../../group-overbook--aab35e--p01/docs/brief.json) | F | 1816 |
| P02 | [同一个实函数，两个复步导数](../../../imaginary-step--aab35e--p02/docs/brief.json) | F | 1817 |
| P03 | [取消一条资格后还有谁能接班](../../../matching-sensitivity--aab35e--p03/docs/brief.json) | F | 1818 |
| P04 | [包络线何时偏离原调制波](../../../sideband-fold--aab35e--p04/docs/brief.json) | F | 1819 |
| P05 | [BIM 两轮协调议程](../../../bcf-rounds--aab35e--p05/docs/brief.json) | C | 1820 |
| P06 | [SFZ 乐器交付包](../../../sfz-portpack--aab35e--p06/docs/brief.json) | C | 1821 |
| P07 | [补纸槽的浆量单](../../../leafcast-dose--aab35e--p07/docs/brief.json) | C | 1871 |
| P08 | [骨料仓的逐盘水量回算](../../../ssd-batchwater--aab35e--p08/docs/brief.json) | C | 1872 |
| P09 | [《候潮杯》双视口缘纸雕](../../../ambiguous-rim--aab35e--p09/docs/brief.json) | A | 1822 |
| P10 | [《遗词渡口》纸上语言接力](../../../heirloom-lexicon--aab35e--p10/docs/brief.json) | B | 1823 |
| P11 | [《交班》一支铅笔的双手桌面舞](../../../tabletop-pas--aab35e--p11/docs/brief.json) | A | 1824 |
| P12 | [《少一把伞》可追溯的消失游行](../../../vanishing-parade--aab35e--p12/docs/brief.json) | A | 1825 |
| P13 | [双读谱](../../../mensurglass--aab35e--p13/docs/brief.json) | D | 1826 |
| P14 | [会晃的夜宵](../../../wobblewaiter--aab35e--p14/docs/brief.json) | B | 1846 |
| P15 | [图书发行地域声明核对](../../../onix-rights--aab35e--p15/docs/brief.json) | C | 1847 |
| P16 | [磁带库的夜班](../../../spoolshift--aab35e--p16/docs/brief.json) | B | 1827 |

## 备选池中实际比较过的机制

| 方向与价值 | 两项关键难点 | 最大不确定性、条件与验证 | 选择依据 |
|---|---|---|---|
| 不规则测温重建边界热通量，研究内部温度能保留多少表面信息 | 热扩散平滑、噪声放大 | 在已知边界输入的数值板上比较误差及传感深度 | flux-depth、wall-inverse 等已覆盖相近反演任务 |
| 观测时间不规则时辨析频谱别名，选择下一次测量时刻 | 区分窗口伪峰、控制比较双方观测预算 | 用相同潜在信号与噪声做配对试验 | alias-observatory、gap-estuary 已有相近研究 |
| 旧纸书配帖推理，玩家按装订关系复原打乱的手稿 | 共轭叶约束、遮挡后保持可解性 | 对每一原创谜面枚举合法排列，检查是否唯一 | Catchword 已用实体配帖约束驱动同类推理 |
| 纸页上两条视线呈现不同时期的街道，作者设计交错长卷 | 条片注册精度、视角串像 | 按角度渲染并观察遮挡，再验证实际折叠误差 | 与既有 lenticular-proof 等技术和体验相近 |
| 方言访问推理游戏，用有限访词券区别音变次序 | 规则馈入与阻断、有限访词下的等价类 | 枚举可问词和规则史，核验案件有证据解 | ferry-of-sounds、dialect-locker 已先行登记 |
| 从纸张孔与单面印迹倒推折叠打孔次序，重建多个等价操作史 | 翻面层序、逆问题多解 | 逐步正向回放并对照观测纸面 | 同期 packet-witness 主操作及输出均接近 |
| 按分段字幕时基校核拼接缝，为媒体编辑还原完整时间轴 | 时间戳回卷、重叠字幕识别 | 对真实分段时间映射与独立播放位置逐条比对 | clock-splice 已覆盖相近机制 |
| 用差分与重复码还原 JCAMP 红外谱，并核对行间检查点 | 压缩标记状态、跨行检查点判定 | 对有参考 XY 值的谱逐点比对和错误定位 | ordinate-relay 的登记优先 |
| 按过线记录、圈数与 Portsmouth 数计算混合艇队名次 | 圈数不同、让时舍入及并列 | 手算与真实格式成绩表复核 | yardstick-finish 的登记优先 |

## 计算环境

原隔离工作区保存过立项与研发文件。重新连接时，工作区 Shell 返回不可用；最后可确认的首波文件清单不等于可取回的未提交源码。所有恢复的代码须绑定新的源码版本和实测证据。本批另行验证了只读权限的标准 Ubuntu CI，探测运行 [47092577985](https://github.com/juglanshutao-sudo/codex-random/actions/runs/47092577985)，Python 3.12.3 及 Google Chrome 可用。该次探测只证明运行环境。