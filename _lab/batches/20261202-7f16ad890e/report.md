# 16 项作品 · 20261202-7f16ad890e

16 个独立目录，4 项研究，4 项有公开需求证据的实用软件。15 项完成至 V3，P07 完成至 V4。每项均有源码、运行入口和针对冻结实现的独立复验。

## 从这里开始

- 想玩六关并挑战最少用板，先开 [余温窑室](../../../annealing-room--7f16ad890e--p09/README.md)。想自己制一张版画，打开 [浮墨水盘](../../../ink-basin--7f16ad890e--p10/README.md)。克隆或下载源码后，在各项目目录执行下表的本机服务命令，然后在浏览器打开对应端口。
- 想听一次跨声部汇合，可下载 [《渡口》第一锚的合奏 WAV](../../../convergence-score--7f16ad890e--p12/rehearsal-A/ensemble.wav)，再比较[同一时间窗的三个独奏](../../../convergence-score--7f16ad890e--p12/rehearsal-A/)。
- 想看研究结论怎样随控制条件改变，从[夜窗寻周期的补值对照](../../../night-window--7f16ad890e--p04/FOLLOWUP.md)开始。

![余温窑室：第三关两块隔板合格出窑](../../../annealing-room--7f16ad890e--p09/evidence/v3-optimum.png)

![浮墨水盘：《潮眼》在桌面工作台的落墨、梳齿与拓印](../../../ink-basin--7f16ad890e--p10/evidence/v3/desktop.png)

## 研究与可复现实验

所有命令在相应项目目录运行，依赖与安装方式见项目首页。

|项目与源码|怎么体验|实测结果与演示|独立审查|
|---|---|---|---|
|[P01 静音刻线 QuietRail](../../../quietrail--7f16ad890e--p01/README.md) · F|对同一段低电平音频切换抖动与误差反馈，沿全部谐波寻找会移动的闲置音。<br>`python quietrail.py run --out reproduced`|72 条量化轨迹；追加 48 条频线与 224 条双轨余量记录。 [演示](../../../quietrail--7f16ad890e--p01/results/spectra.png)|[复验](reviews/P01-final.md)|
|[P02 双发队列](../../../replica-queue-lab--7f16ad890e--p02/README.md) · F|让两个服务台竞速处理同一任务，用同一到达轨迹衡量延迟和机器工时。<br>`python demo.py`|相同零 Pearson 相关的两种依赖结构，在负载 .65 时使平均响应差反号。 [演示](../../../replica-queue-lab--7f16ad890e--p02/evidence/latency-grid.svg)|[复验](reviews/P02-final.md)|
|[P03 重复测量一致性账本](../../../repeatability-ledger--7f16ad890e--p03/README.md) · F|把重复读数按行或按工件抽样，检验两种仪表差值的一致性界限。<br>`python study.py analyze evidence/revised/sample.csv --seed 2026 --draws 999`|修改前后 36,000 条端点覆盖判定相同，256 种极端工件重抽经显式展开核对。 [演示](../../../repeatability-ledger--7f16ad890e--p03/evidence/revised/coverage.png)|[复验](reviews/P03-final.md)|
|[P04 夜窗寻周期](../../../night-window--7f16ad890e--p04/README.md) · F|在同一夜间采样窗盲搜周期，固定数据与频率网格，单独改变跨夜补值。<br>`python experiment.py --out reproduced`|远频八小时窗 1,024 次注入，短缺口插值恢复 931 次，跨夜插值为 0 次。 [演示](../../../night-window--7f16ad890e--p04/results/recovery.png)|[复验](reviews/P04-final.md)|

## 归档、出版与字体工具

所有命令在相应项目目录运行，依赖与安装方式见项目首页。

|项目与源码|怎么体验|实测结果与演示|独立审查|
|---|---|---|---|
|[P05 站序往返](../../../cf-ragged-repack--7f16ad890e--p05/README.md) · C|把实时交错的站点 NetCDF 按站归档，再恢复原次序和变量。<br>`python examples/demo.py --output demo-results`|NCAS 的 4 站 24 条记录 gzip 往返后，7 个变量相同，并检查了损坏的压缩流。 [演示](../../../cf-ragged-repack--7f16ad890e--p05/evidence/v3-ncas-gzip.jsonl)|[复验](reviews/P05-final.md)|
|[P06 书价属地审计](../../../onix-offer-audit--7f16ad890e--p06/README.md) · C|给出国家、日期、订购量，沿 ONIX 原文找出价目及可比的冲突。<br>`python onix_audit.py examples/winter-offers.xml --country US --date 2016-01-02`|独立核对 49/50 册边界、删除通知、供应商别名和税率 7.5/7.05。 [演示](../../../onix-offer-audit--7f16ad890e--p06/evidence/winter.txt)|[复验](reviews/P06-final.md)|
|[P07 版权段落地图](../../../dep5-atlas--7f16ad890e--p07/README.md) · C|把源码文件追到实际胜出的 DEP-5 段，预看删去某一个模式会改变谁的归属。<br>`python dep5atlas.py diff demo/source demo/before.dep5 demo/after.dep5`|独立删除十个模式，26 条完整归属对象与预测逐项相同。 [演示](../../../dep5-atlas--7f16ad890e--p07/demo/reroll.txt)|[复验](reviews/P07-final.md)|
|[P08 连字光标尺](../../../caret-folio--7f16ad890e--p08/README.md) · C|读出字体连字光标，在指定字重将 GDEF 变体引用与 HarfBuzz 的实际输出对照。<br>`python caret_folio.py samples/AxisProof.ttf --glyph fi --harfbuzz ltr --axis wght=650`|原创变体字体的 fi 光标从 300 移到 360、380 设计单位；独评交叉测了七个轴点。 [演示](../../../caret-folio--7f16ad890e--p08/evidence/axis-650.json)|[复验](reviews/P08-final.md)|

## 可直接玩的作品与创作工具

所有命令在相应项目目录运行，依赖与安装方式见项目首页。

|项目与源码|怎么体验|实测结果与演示|独立审查|
|---|---|---|---|
|[P09 余温窑室](../../../annealing-room--7f16ad890e--p09/README.md) · B|六张窑单中逐拍调整热传递；合格后挑战更少的隔板，逐拍回看自己的纪录。<br>`python -m http.server 3709 --bind 127.0.0.1`|六关理论最低用板 2/2/2/2/2/4；测试跨工单并发和同关陈旧写入。 [演示](../../../annealing-room--7f16ad890e--p09/index.html)|[复验](reviews/P09-final.md)|
|[P10 浮墨水盘](../../../ink-basin--7f16ad890e--p10/README.md) · A|在水面落墨、拖梳，将可回放的工序刻成一张纹理拓片。<br>`python -m http.server 3710 --bind 127.0.0.1`|26 步工序重开后像素一致；三个实测局部对 8×8 参考的 RGB 误差下降 60.9%。 [演示](../../../ink-basin--7f16ad890e--p10/index.html)|[复验](reviews/P10-final.md)|
|[P12 汇合点卡农](../../../convergence-score--7f16ad890e--p12/README.md) · D|让三个速度不同的卡农声部在选定锚点汇合，单听各轨并核对每个音的到达时差。<br>`python canon.py verify demo`|一处锚前、中、后的时差为 564.583、0、651.563 ms；轨道叠回误差至多一个 PCM 单位。 [演示](../../../convergence-score--7f16ad890e--p12/rehearsal-A/ensemble.wav)|[复验](reviews/P12-final.md)|
|[P16 藏脊诗排字台](../../../spine-compositor--7f16ad890e--p16/README.md) · D|用原文单词排出可核出处的藏脊诗，为中心词增删翼词并重验 50% 或 100% 规则。<br>`python spine.py read examples/wing-score.json`|《Soundings》7 个中心词、15 个翼词；从旧稿重建定稿逐字节相同。 [演示](../../../spine-compositor--7f16ad890e--p16/examples/wing-proof.txt)|[复验](reviews/P16-final.md)|

## 可复核的算法工作台

所有命令在相应项目目录运行，依赖与安装方式见项目首页。

|项目与源码|怎么体验|实测结果与演示|独立审查|
|---|---|---|---|
|[P11 可交换词堆](../../../commutation-heap--7f16ad890e--p11/README.md) · G|按独立关系交换相邻事件，回放自写路径并定位第一个非法交换在原日志的位置。<br>`python trace.py replay examples/equivalent.json examples/detour.steps.json`|6,696 条用户路径中 1,344 条合法，其余 5,352 条首错位置与对照一致。 [演示](../../../commutation-heap--7f16ad890e--p11/evidence/v3-user-steps.txt)|[复验](reviews/P11-final.md)|
|[P13 同伴轮换证明簿](../../../roommate-rotations--7f16ad890e--p13/README.md) · G|给出每个人的偏好，用可重放的拒绝与轮换解释最后的配对或空名单。<br>`python demo.py`|全 1,296 个四人实例通过穷举，512 人无解例的 41 次轮换可独立审核。 [演示](../../../roommate-rotations--7f16ad890e--p13/evidence/demo.txt)|[复验](reviews/P13-final.md)|
|[P14 余数还原簿](../../../residue-fraction--7f16ad890e--p14/README.md) · G|从重叠模像还原有界分数；面对冲突，逐项省略观测并列出仍可认证的候选。<br>`python residue.py omit-one examples/suspect-row.json`|90,077 个小域组合对照无分歧；实测模 8 的冗余和第三训练行的单点冲突。 [演示](../../../residue-fraction--7f16ad890e--p14/evidence/overlap-growth.txt)|[复验](reviews/P14-final.md)|
|[P15 巡边卷轴](../../../route-spool--7f16ad890e--p15/README.md) · G|把路段表编为覆盖每条边的最短闭行，按边号回放增补、平行边和零费用绕行。<br>`python spool.py verify examples/quay.json evidence/v1/quay.plan.json`|235 个小图对照；5,000 点、10,000 边的合成偶度图跨进程导入与回放。 [演示](../../../route-spool--7f16ad890e--p15/evidence/v1/quay.plan.json)|[复验](reviews/P15-final.md)|

## 需求依据与研究边界

四项实用软件各有公开使用场景。P05 对应 [NCAS 的不等长站点观测](../../../cf-ragged-repack--7f16ad890e--p05/README.md)，P06 对应[书目交换中的属地、时效和数量报价](../../../onix-offer-audit--7f16ad890e--p06/REFERENCES.md)，P07 对应 [Debian 源包版权声明的实际维护](../../../dep5-atlas--7f16ad890e--p07/README.md)，P08 对应[字体制作中已有用户报告的连字光标问题](../../../caret-folio--7f16ad890e--p08/README.md)。每个项目的首页或参照文档比较了至少三个真实参照及适用差距。

四项研究均在合成数据上对明确假设做比较。完整预案与首轮结果首次公开于同一 Git 提交，实验前的会话派单有工作顺序记录。后续敏感性分析在项目内标明为追加实验。

## 执行与保存

- 采用 create_batch。批次主负责人独立登记，16 名项目负责人按槽位分波实现。六个并发工作位加一名主负责人。研究问题、方法、复现由 questions、methods、reproduce 三名独立评审分别承担；formats、visual、systems 按项目类型独立复验普通项目。共 24 项必需的独立终审责任。主负责人另参与 P01、P07、P14 的实质修订，验收由其他评审完成。
- Linux x86-64，Python 3.12.14、Node 24.22.3、Chromium 156。两个界面项目使用指定 Codex Designer 分支，检查桌面、窄屏、触控及重开。截图来自实际运行。
- [选题、竞合和登记](discovery.md) · [候选比较](candidate-pool.tsv) · [初次实验复跑](reproduction.md) · [16 个入口的洁净目录验收](entry-check.md)。
- [原始登记提交](https://github.com/juglanshutao-sudo/codex-random/commit/47e6be4894c4128106461bd8e0f2eb5677ca7890) · [本批代码分支](https://github.com/juglanshutao-sudo/codex-random/tree/batch/20261202-7f16ad890e) · [共同登记中的最终提交及逐项来源](https://github.com/juglanshutao-sudo/codex-random/tree/lab/coordination/registry/20261202-7f16ad890e)。索引从规范项目元数据重新生成。

## 尚未覆盖的范围

|项目|已知范围|
|---|---|
|P01|有限合成 PCM；尚无音乐语料或可闻性评价。|
|P02|同步双机、指数边际和即时取消；近临界百万件窗口仍精度不足。|
|P03|工件和读数均为模拟，覆盖的是单个端点。|
|P04|事后缺口对照限于指定模拟窗与阈值；实际巡天待测。|
|P05|支持 README 列明的 NetCDF-3 timeSeries 编码。|
|P06|离线报价快照；成交价与历史消息回放超出范围。|
|P07|检查声明匹配；法律上的权利归属需结合原始授权。|
|P08|输出为指定方向的字形坐标；屏幕选区取决于应用。|
|P09|纪录保存在本机同源存储；只有通关标记的旧档须重玩以建立路线。|
|P10|手机用 Chromium 触控模拟；实体手机与纸张印样待验证。|
|P11|只处理有限词与固定独立关系。|
|P12|三种内置试听音色；尚无独立听众评价。|
|P13|完整、严格、偶数人数的偏好表；未涵盖同分偏好。|
|P14|界限及来源独立性由用户保证；可同时存在多个合法候选。|
|P15|精确奇点匹配上限 20；大实例性能测量仅涵盖偶度图。|
|P16|英语中心词、等宽排版；课堂读者试用待做。|
