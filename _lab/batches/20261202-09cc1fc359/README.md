# 20261202-09cc1fc359 · 作品与进度

模式 create_batch。共同登记为 [13f2c352](https://github.com/juglanshutao-sudo/codex-random/commit/13f2c35241b015b4e12a1b6788cc6da8a72c988e)。本表按实际阶段列出各入口。

| 槽位 | 作品与源码 | 类别 | 核心体验 | 可复制入口 | 当前阶段 |
|---|---|---|---|---|---|
| P01 | [整数分拆均匀抽样的余量窗口](../../../partition-tilt-window--09cc1f--p01/) | F | 设定总和、批量与可缓存的小部件种数，寻找预计算成本可以摊销的区间，并查看被拒绝的抽样与理论概率。 | [使用说明](../../../partition-tilt-window--09cc1f--p01/README.md) | V3 待独立终验 |
| P02 | [状态合并后，记住前一步何时值得](../../../macrostate-memory--09cc1f--p02/) | F | 指定微观转移与分组，观察宏观一步模型、二阶模型和知道微观结构的过滤器在不同训练长度下的预测损失。 | `python3 -B study.py run` | V3 待独立终验 |
| P03 | [有限历史能学准末次成功停止点吗](../../../last-success-learning--09cc1f--p03/) | F | 生成各时刻成功机会不同的独立伯努利序列，只向策略提供过去若干完整序列，比较它们停在最后一次成功的概率。 | `python3 -B run.py study --out reproduction` | V3 待独立终验 |
| P04 | [容量一处变动后还能沿用多少最小割](../../../cut-tree-reuse--09cc1f--p04/) | F | 选图族、更新一条边的容量，再发起一批端点查询；逐项检查原割树是否足以证明新答案，以及何时重建更省。 | [使用说明](../../../cut-tree-reuse--09cc1f--p04/README.md) | V3 待独立终验 |
| P05 | [鼓轨换谱器](../../../drum-map-press--09cc1f--p05/) | C | 选中 SMF 的轨和通道，逐音高确认用途，查看目标音高碰撞，保存可直接导入的新 MIDI。 | [使用说明](../../../drum-map-press--09cc1f--p05/README.md) | V3 待独立终验 |
| P06 | [街机分卷归档台](../../../clonezip-forge--09cc1f--p06/) | C | 指定目标 machine、同版本清单与本地父/子 ZIP，检查所需芯片的实际来源，生成单机可审核的 ROM ZIP。 | `python3 clonezip.py --xml examples/input/list.xml --machine clockj --source clockj=examples/input/clockj.zip --source clock=examples/input/clock.zip --out my-clockj` | V3 待独立终验 |
| P07 | [OBS 素材迁移台](../../../obs-media-rehome--09cc1f--p07/) | C | 提供原导出、本地媒体根和旧新目录映射，核对候选与歧义，把确定的本地媒体写入可重新导入的场景副本。 | `python3 -B demo.py` | V1 已冻结，按反馈改进 |
| P08 | [双面贴片坐标转换台](../../../placement-turntable--09cc1f--p08/) | C | 导入贴片位置文件，声明单位、参考视角及零点，叠加指定封装或位号修正，审核每个贴片的目标坐标和方向，导出 CPL。 | `python3 turntable.py examples/mm.csv examples/profile.json --checkpoints examples/triangle-checkpoints.json --out triangle-delivery` | V3 待独立终验 |
| P09 | [音系排序证据簿](../../../strata-tableau--09cc1f--p09/) | G | 编辑每个输入的候选违反数，标出期待胜者，重新求解，并沿证据回到矛盾的原表行。 | [使用说明](../../../strata-tableau--09cc1f--p09/README.md) | V3 待独立终验 |
| P10 | [缺失的晶面](../../../bragg-ledger--09cc1f--p10/) | F | 在体心、面心与原始立方常规晶胞中改变基元散射权重，查看某个 hkl 为何由强变弱或保持消失。 | [使用说明](../../../bragg-ledger--09cc1f--p10/README.md) | V3 待独立终验 |
| P11 | [临界点环绕簿](../../../nyquist-witness--09cc1f--p11/) | F | 输入低阶连续时间环路，扫增益并重放复平面采样；对照闭环右半平面根数找出固定频网漏判的实例。 | `python -B run.py examples/lesson.json --out replay` | V3 待独立终验 |
| P12 | [流色印版](../../../cycle-plates--09cc1f--p12/) | D | 在索引画布上画图，标记独立色带，设置正反方向、步长和相位，播放并导出普通播放器可读的逐帧精灵表。 | `python -m http.server 8000 --bind 127.0.0.1` | V1 已冻结，按反馈改进 |
| P13 | [芽线棋桌](../../../sprout-atlas--09cc1f--p13/) | B | 从种点拖出不交叉的曲线再种下新点，封住对手最后一条路；可本地换手、重试残局和逐手重放。 | `python3 -m http.server 8000` | V1 已冻结，按反馈改进 |
| P14 | [四角归王](../../../corner-king--09cc1f--p14/) | B | 攻方封路并夹吃，守方开道护送王至任一角堡；用内置攻守残局熟悉王座与边缘的特殊情况。 | [使用说明](../../../corner-king--09cc1f--p14/README.md) | V1 已冻结，按反馈改进 |
| P15 | [环轨吃子](../../../loopward-capture--09cc1f--p15/) | B | 在六乘六棋盘移动棋子，切向驶入一个或多个外环，沿畅通的轨道吃掉首个敌子；从练习残局进入完整对局。 | [使用说明](../../../loopward-capture--09cc1f--p15/README.md) | V3 待独立终验 |
| P16 | [回录之室](../../../room-palimsest--09cc1f--p16/) | A | 播放一段原创读音与敲击，选定一个房间，逐代将上一代输出送回同一房间，切换第0、1、4、8代或导出一段演出。 | `python3 -m http.server 8016 --bind 127.0.0.1` | V1 已冻结，按反馈改进 |

目前仅在独立工作分支保存，合格交付 0/16。P01–04 与 P10–11 按研究标准配置三项独审职责；P05–09、P12–16 按作品性质安排实际使用检查。V2 修复和 V3 深化按下方审查意见推进。

[选题与并发查重](selection.md) · [研究候选池](candidates.json) · [视觉方法](design.md) · [独立审查证据](reviews/) · [首次登记回执](registration.json)
