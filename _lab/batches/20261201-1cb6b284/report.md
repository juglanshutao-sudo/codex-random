# 实验室批次 20261201-1cb6b284

## 先体验

从 P02 的一条消失的细线看研究反例，从 P05 的同刻踏板样本看设备消息次序怎样改变结果，或打开 P09 从第一块双色灯画开始推理。浏览器游戏可下载项目文件在本地运行；命令行与实验在各自目录中运行。

## 项目与复现

|槽位|项目|分类|可体验的结果|状态|证据|
|---|---|---|---|---|---|
|P01|[阶台标定](../../../calibration-terraces--1cb6--p01/README.md)|工程科研|两种稳定平台曲线的平均误差减少约 42%；平台漂移后仅减少 5.13%，并有 20/80 个种子变差。|已完成研发与独立复验|[体验或结果](../../../calibration-terraces--1cb6--p01/results/overview.svg) · [独立评审](../../../calibration-terraces--1cb6--p01/review/README.md) · [实测](../../../calibration-terraces--1cb6--p01/review/verification.txt)|
|P02|[消失的细线](../../../seam-witness--1cb6--p02/README.md)|工程科研|预登记图像的新邻接灰度差降低 22.2%，追加图像仅降低 11.9%；唯一最优路径也会抹掉细线。|已完成研发与独立复验|[体验或结果](../../../seam-witness--1cb6--p02/evidence/comparison.png) · [独立评审](../../../seam-witness--1cb6--p02/review/README.md) · [实测](../../../seam-witness--1cb6--p02/review/verification.txt)|
|P03|[碰撞计数台](../../../collision-counter--1cb6--p03/README.md)|基础系统|96 个计数器下低频键平均多报从 16.12 降至 11.74；分别控制组间和组内顺序可复现不同误差。|已完成研发与独立复验|[体验或结果](../../../collision-counter--1cb6--p03/evidence/collision-errors.png) · [独立评审](../../../collision-counter--1cb6--p03/review/README.md) · [实测](../../../collision-counter--1cb6--p03/review/verification.txt)|
|P04|[开关时刻](../../../switch-hour--1cb6--p04/README.md)|工程科研|用解析周期核对恒温器；最粗步长只数到 12 次，拆步在全部六档重现 38 次。|已完成研发与独立复验|[体验或结果](../../../switch-hour--1cb6--p04/figures/switch-hour.png) · [独立评审](../../../switch-hour--1cb6--p04/review/README.md) · [实测](../../../switch-hour--1cb6--p04/review/verification.txt)|
|P05|[踏板音符账](../../../pedal-ledger--1cb6--p05/README.md)|实用软件|读同一 MIDI 文件可分别看到松键、踏板释放和同刻轨序分歧；边界样本给出 250 与 500 毫秒两个尾音模型。|已完成研发与独立复验|[体验或结果](../../../pedal-ledger--1cb6--p05/evidence/boundary.txt) · [独立评审](../../../pedal-ledger--1cb6--p05/review/README.md) · [实测](../../../pedal-ledger--1cb6--p05/review/verification.txt)|
|P06|[脚注回航](../../../note-return--1cb6--p06/README.md)|实用软件|找出前向和回程链接的断点；对《战争与和平》393 个书脊文档中的 137 处脚注逐一核对。|已完成研发与独立复验|[体验或结果](../../../note-return--1cb6--p06/evidence/v3.txt) · [独立评审](../../../note-return--1cb6--p06/review/README.md) · [实测](../../../note-return--1cb6--p06/review/verification.txt)|
|P07|[棋钟记谱](../../../clock-scoresheet--1cb6--p07/README.md)|实用软件|真实棋谱逐手还原独立棋钟，给缺测区间标出合计、矛盾和唯一可推的剩余用时。|已完成研发与独立复验|[体验或结果](../../../clock-scoresheet--1cb6--p07/evidence/v3-residual.txt) · [独立评审](../../../clock-scoresheet--1cb6--p07/review/README.md) · [实测](../../../clock-scoresheet--1cb6--p07/review/verification.txt)|
|P08|[字幕时钟拼接](../../../clock-splice--1cb6--p08/README.md)|实用软件|把分片字幕和逐词时间标签还原到同一时钟；100 段公开样本的 600 个区间由 ffprobe 回读核对。|已完成研发与独立复验|[体验或结果](../../../clock-splice--1cb6--p08/evidence/karaoke/track.vtt) · [独立评审](../../../clock-splice--1cb6--p08/review/README.md) · [实测](../../../clock-splice--1cb6--p08/review/verification.txt)|
|P09|[双墨灯谜](../../../lantern-nono--1cb6--p09/README.md)|游戏|四关原创双色数织；可从行列的完整可行排列核对提示，通关后重开灯册。|已完成研发与独立复验|[体验或结果](../../../lantern-nono--1cb6--p09/game.zip) · [独立评审](../../../lantern-nono--1cb6--p09/review/README.md) · [实测](../../../lantern-nono--1cb6--p09/review/verification.txt)|
|P10|[风标对航](../../../tack-signals--1cb6--p10/README.md)|游戏|两艇同时选旗，经过两道标门后冲线；同图重赛可逐拍比较自己上一场的航迹。|已完成研发与独立复验|[体验或结果](../../../tack-signals--1cb6--p10/game.zip) · [独立评审](../../../tack-signals--1cb6--p10/review/README.md) · [实测](../../../tack-signals--1cb6--p10/review/verification.txt)|
|P11|[蓝晒标本](../../../contact-garden--1cb6--p11/README.md)|视觉艺术|从同一种子重印三张虚构植物蓝晒，分别改变纸张、压力和曝光；九个示例文件逐字节重现。|已完成研发与独立复验|[体验或结果](../../../contact-garden--1cb6--p11/examples/ebb-tide/contact-sheet.png) · [独立评审](../../../contact-garden--1cb6--p11/review/README.md) · [实测](../../../contact-garden--1cb6--p11/review/verification.txt)|
|P12|[异拍谱](../../../phase-score--1cb6--p12/README.md)|创作工具|四个独立周期声部组成《潮线》；MIDI、WAV 和事件表共用时间轴，可对听只改动一个声部后的差异。|已完成研发与独立复验|[体验或结果](../../../phase-score--1cb6--p12/evidence/tideline/audition.wav) · [独立评审](../../../phase-score--1cb6--p12/review/README.md) · [实测](../../../phase-score--1cb6--p12/review/verification.txt)|
|P13|[转写机台](../../../transducer-desk--1cb6--p13/README.md)|基础系统|编译并组合两台带末端输出的转导器，显示接受与拒绝轨迹，判断等价或给出反例。|已完成研发与独立复验|[体验或结果](../../../transducer-desk--1cb6--p13/evidence/product.svg) · [独立评审](../../../transducer-desk--1cb6--p13/review/README.md) · [实测](../../../transducer-desk--1cb6--p13/review/verification.txt)|
|P14|[色带字车](../../../ribbon-carriage--1cb6--p14/README.md)|基础系统|从打印字节追到纸上落针，也能从同一墨点追回两次套印的源偏移；样张有 3,928 个点、5,192 次击针。|已完成研发与独立复验|[体验或结果](../../../ribbon-carriage--1cb6--p14/examples/proof/page-001.png) · [独立评审](../../../ribbon-carriage--1cb6--p14/review/README.md) · [实测](../../../ribbon-carriage--1cb6--p14/review/verification.txt)|
|P15|[断词工坊](../../../hyphen-lab--1cb6--p15/README.md)|AI 工作流|用 1,753 个真实排版例外词训练和验证断词模型，可追查特征、纠正标注并在版面宽度内选择断点。|已完成研发与独立复验|[体验或结果](../../../hyphen-lab--1cb6--p15/evidence/workflow.txt) · [独立评审](../../../hyphen-lab--1cb6--p15/review/README.md) · [实测](../../../hyphen-lab--1cb6--p15/review/verification.txt)|
|P16|[步道里程桩](../../../trail-stations--1cb6--p16/README.md)|实用软件|沿 2,400 个实测轨迹点每 250 米设站，生成 12 个桩，可从每一桩回查两个原始观测点。|已完成研发与独立复验|[体验或结果](../../../trail-stations--1cb6--p16/evidence/stone-stations.png) · [独立评审](../../../trail-stations--1cb6--p16/review/README.md) · [实测](../../../trail-stations--1cb6--p16/review/verification.txt)|

## 图版与上手命令

|双墨灯谜 · 双色游程|蓝晒标本 · 原创联印|
|---|---|
|![双墨灯谜实际游玩画面](../../../lantern-nono--1cb6--p09/evidence/v3-desktop.png)|![三张植物接触印相](../../../contact-garden--1cb6--p11/examples/ebb-tide/contact-sheet.png)|

在对应的项目目录运行。两款游戏也可以下载表中的离线包。

|项目|启动或复现命令|
|---|---|
|P01 阶台标定|`python run.py --no-plot`|
|P02 消失的细线|`python experiment.py --out replay`|
|P03 碰撞计数台|`python study.py --width 32 --out replay`|
|P04 开关时刻|`python experiment.py`|
|P05 踏板音符账|`python pedal_ledger.py examples/study.mid`|
|P06 脚注回航|`python note_return.py examples/workshop.epub`|
|P07 棋钟记谱|`python scoresheet.py examples/yyznGmXs.pgn`|
|P08 字幕时钟拼接|`python clock_splice.py examples/tide-clock/index.m3u8 result`|
|P09 双墨灯谜|`python -m http.server 3000`|
|P10 风标对航|`python -m http.server 3000`|
|P11 蓝晒标本|`python contact_garden.py --seed ebb-tide --count 3 --out my-edition`|
|P12 异拍谱|`python phase.py render examples/tideline.json my-tideline`|
|P13 转写机台|`python -m desk run evidence/product.fst かん --trace`|
|P14 色带字车|`python print_job.py render examples/tide.prn my-proof --paper 4 3`|
|P15 断词工坊|`python hyphen_lab.py predict proofreader --explain`|
|P16 步道里程桩|`python trail_stations.py examples/stone-mountain.gpx --spacing 250 --out my-stations`|

## 计数与交付依据

收录 16 个项目，含 4 项完成实验的探索研究，7 项计入需求配额。需求项的来源和观察范围见项目说明。独立评审任务 24 次，按项目和不同评审身份计数，复验不重复计入。

主智能体独立维护本批 Git 历史，16 名负责人分波实施，部分负责人交叉评审其他项目。并发上限为 7，含主智能体。评审查看冻结的提交或有内容摘要的制品，并记录复现命令、反例与修正。实验结论仅适用于各自已测的数据、参数和运行条件。

部分负责人曾遇到宿主用量中断。本批沿用原登记恢复，主智能体补完 P04 的实验说明、P07 的唯一余数归因和 P08 的逐词字幕时钟，P07、P08 分别交由原独立评审重新验证。两款游戏以随仓离线包交付；实际操作与截图来自 Chromium，未发布在线服务。

初始工作区、历史对照、并发登记冲突和候选取舍见[选题记录](discovery.md)。全仓按作品类别浏览的入口见[实验室目录](https://github.com/juglanshutao-sudo/codex-random/blob/main/_lab/catalog/README.md)。
