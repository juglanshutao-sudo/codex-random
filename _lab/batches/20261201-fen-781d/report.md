# Fen 批次交付记录

**20261201-fen-781d** · 已核对完整交付 16/16。

[打开批次作品目录](index.html) · [全仓索引](../../catalog/README.md) · [立项与备选](selection.md) · [远端登记](https://github.com/juglanshutao-sudo/codex-random/tree/lab/coordination/registry/20261201-fen-781d)

从仓库根运行 `python3 _lab/batches/20261201-fen-781d/serve.py`，打开终端显示的本机地址。在独立 ZIP 解压目录中只需运行 `python3 start.py`。网页入口支持按类别、名称和机制查找；每项都有进入源码目录后的运行命令。归档可用同目录的 pack.py 重建。

**先体验** [双页描迹](../../../sheet-moth--fen--p15/index.html) 的一次绕圈换页、[宫阙投书](../../../palace-parcel--fen--p16/index.html) 的首案，或听 [《雨尺》](../../../grain-almanac--fen--p12/samples/edition-37/mix.wav)。数值实验可从 [日晷与历表](../../../sun-dial-drift--fen--p01/README.md) 或 [首碰分布](../../../urn-collision--fen--p04/README.md) 开始。

|槽位 / 源码|类别与体验|最终验收证据|状态与复验|
|---|---|---|---|
|P01 [日晷时差](../../../sun-dial-drift--fen--p01/README.md)|工程科研 · 用均时差近似预测日晷时间，再以星历核对|2023 年 365 天独立 JPL 数据中，轨道模型最大残差 2.18 秒；简谐近似有 57 天超过 30 秒。 [样本或成果](../../../sun-dial-drift--fen--p01/evidence/annual-comparison.png)|已完成 · [独立复验](reviews/P01-final.md)|
|P02 [候间长度](../../../waiting-room-length--fen--p02/README.md)|工程科研 · 区分随机时刻观察、续期起点和关窗截断|原实验 73,728 次观察；新增 147,456 条记录与 54 个理论值独立复算。 [样本或成果](../../../waiting-room-length--fen--p02/evidence/startup.csv)|已完成 · [独立复验](reviews/P02-final.md)|
|P03 [差值溪流](../../../delta-rill--fen--p03/README.md)|基础系统 · 按块编码时间戳、解码并核对整份文件开销|长间隔计数相同，仅重新排列，16 个种子全部翻转 Rice 与 LEB 的排序；332 个 USGS 时刻，毫秒流为 835 对 996 字节。 [样本或成果](../../../delta-rill--fen--p03/evidence/followup.csv)|已完成 · [独立复验](reviews/P03-final.md)|
|P04 [初碰分布](../../../urn-collision--fen--p04/README.md)|工程科研 · 计算第一次重复出现的概率并定位生日近似失效区间|七种分布、105,000 次模拟；单热点条件化后最大误差由 0.167889 降到 0.000115。 [样本或成果](../../../urn-collision--fen--p04/evidence/survival.png)|已完成 · [独立复验](reviews/P04-final.md)|
|P05 [晶体环表](../../../star-section-ledger--fen--p05/README.md)|实用软件 · 将 CIF 循环重建为逐格可追溯的表|Gemmi 对照 110 个值；独立复查原始字节、空值和残行，补齐 CIF 版本标记边界。 [样本或成果](../../../star-section-ledger--fen--p05/samples/NA.cif)|已完成 · [独立复验](reviews/P05-final.md)|
|P06 [音色循环账](../../../aiff-loopledger--fen--p06/README.md)|实用软件 · 重建 AIFF 保持和释放循环，试听往返播放|独立解码逐帧核对 28,796 帧；非法 INST 值仍可在报告警告后救出有效音频。 [样本或成果](../../../aiff-loopledger--fen--p06/samples/release.wav)|已完成 · [独立复验](reviews/P06-final.md)|
|P07 [缩略图集巡检](../../../vtt-spritesheet--fen--p07/README.md)|实用软件 · 按时间查找播放器缩略图并核对裁切范围|真实 Plyr 轨道 184 条引用；最终审核对 18 个 PNG 与源图相应像素。 [样本或成果](../../../vtt-spritesheet--fen--p07/examples/preview-2.500.png)|已完成 · [独立复验](reviews/P07-final.md)|
|P08 [PAM 元组巡检](../../../pam-tuplecheck--fen--p08/README.md)|实用软件 · 在持续输入的像素流上边读边核查与拆帧|跨 5、7 通道的 8/16 位管道检查；独立基准的新版中位耗时分别缩短到原版的约 45% 和 54%。 [样本或成果](../../../pam-tuplecheck--fen--p08/evidence/mixed.jsonl)|已完成 · [独立复验](reviews/P08-final.md)|
|P09 [意图格](../../../intent-lattice--fen--p09/README.md)|基础系统 · 从二元表生成概念格、蕴含反例和规则基|689 个小背景穷举；12 属性以内的独立复核包含 4,337 个子集，验证推导及不可冗余性。 [样本或成果](../../../intent-lattice--fen--p09/evidence/basis.json)|已完成 · [独立复验](reviews/P09-final.md)|
|P10 [纽扣托管桌](../../../button-escrow--fen--p10/README.md)|游戏 · 在拿走按钮和留筹加码之间与电脑博弈|走完七轮、保存和重放，独立求解器核对 12 个决策画面中的 21 个合法选项。 [样本或成果](../../../button-escrow--fen--p10/index.html)|已完成 · [独立复验](reviews/P10-final.md)|
|P11 [同余窑](../../../congruence-kiln--fen--p11/README.md)|基础系统 · 验证基项等式，导出证明或可执行反模型|320 条等式的证书由 1,077,398 字节降到 15,865 字节；独立检查 20 个模型求值和三类伪造。 [样本或成果](../../../congruence-kiln--fen--p11/examples/periods.eq)|已完成 · [独立复验](reviews/P11-final.md)|
|P12 [颗粒年鉴](../../../grain-almanac--fen--p12/README.md)|创作工具 · 用可编辑颗粒乐谱把录音渲染成立体声作品|《雨尺》11 秒、214 个颗粒；新旧配方逐字节重放，反相源通过新声道策略恢复。 [样本或成果](../../../grain-almanac--fen--p12/samples/edition-37/mix.wav)|已完成 · [独立复验](reviews/P12-final.md)|
|P13 [复位词](../../../synchrony-word--fen--p13/README.md)|基础系统 · 求让所有状态汇合的最短词，核对有界搜索的证书|穷举 746 台三状态以内的二元自动机；新增可验证上下界，搜索预算不足仍可给出构造词。 [样本或成果](../../../synchrony-word--fen--p13/evidence/fallback.json)|已完成 · [独立复验](reviews/P13-final.md)|
|P14 [分段语种校订](../../../folio-language--fen--p14/README.md)|AI 工作流 · 训练字符模型，按段标语言、拒答并保存编辑决定|180 段新语料：默认接受 38 段全对；可选模式接受 69 段，62 段正确。 [样本或成果](../../../folio-language--fen--p14/evidence/compare-v3.json)|已完成 · [独立复验](reviews/P14-final.md)|
|P15 [双页描迹](../../../sheet-moth--fen--p15/README.md)|交互艺术 · 画出围绕零的曲线，观察平方根连续换页|鼠标和触屏检查绕行、导出与重开；修复原先折叠的 20 像素边缘手势。 [样本或成果](../../../sheet-moth--fen--p15/index.html)|已完成 · [独立复验](reviews/P15-final.md)|
|P16 [宫阙投书](../../../palace-parcel--fen--p16/README.md)|游戏 · 结合宫室距离、门牌与证词推理，实名投递|独立算法检查 1,003 个谜面；评审者仅凭可见证据通关三案，核对 9 间房的证书。 [样本或成果](../../../palace-parcel--fen--p16/index.html)|已完成 · [独立复验](reviews/P16-final.md)|

## 配额、人员和版本

P01–P04 是探索项目。四组均有事先约定的假设、比较基线、原始结果和三个独立的 V1 审查任务。P05–P08、P12、P14 六项按公开工作流证据登记实用需求，分别涉及晶体学文件交换、采样音色迁移、视频播放器缩略图、PAM 像素管道、颗粒合成和语料的语言过滤。各 README 区分了实际观察和作者推断。

真实任务为 /root 主智能体和 /root/p01 至 /root/p16 十六名项目负责人。最多同时运行主智能体和六个子任务，后续波次复用已经结束的名额。所有项目均由不同于其作者的任务执行独立复验；V1 的研究分别覆盖文献、方法与复现，界面作品还先交截图盲审。主智能体参与 P04、P08、P09 的后期开发，复验分别由其他任务承担。首次运行的部分代理曾遇到宿主额度中断，恢复后沿用本批身份和登记。

Linux x86_64，CPython 3.12、Node、Chromium、Pillow、FFmpeg 等按项目需要使用。三个交互作品均有实测桌面与移动视口截图。无实体采样器及手机实机验证。每项目的 README、阶段文件和 project.json 关联研究来源、可执行版本、测试命令、独立评审人与证据摘要。

|槽位|被复验的源码提交|复验与范围边界|
|---|---|---|
|P01|[94201c4da](https://github.com/juglanshutao-sudo/codex-random/commit/94201c4dac50c7ad16c2b2d96a1335849db5e60f)|外部校时是指定历表条件下的离线核对。|
|P02|[572d35056](https://github.com/juglanshutao-sudo/codex-random/commit/572d35056e9f9e23407ca8f07c30c47f65647380)|结果取决于离散间隔分布和记录窗口。|
|P03|[7c74a649c](https://github.com/juglanshutao-sudo/codex-random/commit/7c74a649cfc06cfc94a0e74638ef9aa41445404f)|实测目录只有一个日期。|
|P04|[b0726ac2f](https://github.com/juglanshutao-sudo/codex-random/commit/b0726ac2f0a6b723d8452f852320c918e5dc6f44)|条件化的改进是在已见案例上检验。|
|P05|[1cd12edf4](https://github.com/juglanshutao-sudo/codex-random/commit/1cd12edf4b29bb05d22dbb9a1a6232d8bddce961)|面向 CIF1 数据文件，结构语义验收另需词典。|
|P06|[3bebe0947](https://github.com/juglanshutao-sudo/codex-random/commit/3bebe0947c4aa4332638cb53b20a0e533bedc755)|Korg 兼容判断对照手册，未作实体采样器测试。|
|P07|[3e6d213f2](https://github.com/juglanshutao-sudo/codex-random/commit/3e6d213f2c297648bb6ebba2bc7be7c64ef35d3a)|播放器的实际渲染策略各异。|
|P08|[4eab4b16e](https://github.com/juglanshutao-sudo/codex-random/commit/4eab4b16eab6030033d870738a366ee6985e4e73)|性能数字对应这台机器和指定夹具。|
|P09|[9d9c8c445](https://github.com/juglanshutao-sudo/codex-random/commit/9d9c8c445398e23cc9b6133b9400859368974fc4)|推导规则基的命令显式限制为 12 个属性。|
|P10|[0256b6184](https://github.com/juglanshutao-sudo/codex-random/commit/0256b618465d7d5f76901f440c99d536ae683961)|移动端以 Chromium 触屏模拟验证。|
|P11|[c760b0393](https://github.com/juglanshutao-sudo/codex-random/commit/c760b0393ddcf3e437c50f019776dc2c7d8678b0)|对象为无变量基项等式。|
|P12|[14a8400f3](https://github.com/juglanshutao-sudo/codex-random/commit/14a8400f3fa004e8ad5b917958774d066fa13fb2)|自动声道判断按整段进行。|
|P13|[ee9de27f8](https://github.com/juglanshutao-sudo/codex-random/commit/ee9de27f8b8dba029f08680c5794dcf8909b3b45)|备用词不一定最短，区间明确保留不确定性。|
|P14|[c12cec182](https://github.com/juglanshutao-sudo/codex-random/commit/c12cec1824b43c164efa82f6f10b9c6b7934368b)|新语料上的覆盖与精度存在实测取舍。|
|P15|[81255febc](https://github.com/juglanshutao-sudo/codex-random/commit/81255febc3f767eb54797c675e23681ef881e7c5)|绘制和交互实际在 Chromium 核验。|
|P16|[08eeea4ce](https://github.com/juglanshutao-sudo/codex-random/commit/08eeea4ce9e091635658797ba0210907bba398a9)|手机验收使用模拟视口与触屏。|

## 保存与重验

登记事务为 [2d2f3c2](https://github.com/juglanshutao-sudo/codex-random/commit/2d2f3c214b00c357e4f75142fc476bff7daac8d9)，序号 754–769。并发推送被拒后重新读取登记、撤回相近题目、重算序号。首批 V1 随 57a74c1 合入 main。所有批次 Git 操作由主智能体处理，公共目录从当时最新 main 的根目录和 projects/ 子目录元数据重新生成，并检查既有条目覆盖。

运行 `python3 _lab/batches/20261201-fen-781d/verify.py --run` 可核对 16 项的证据摘要并执行记录的测试。可加 `--slot P07` 单独复验。Web 流程和完整重实验的命令见每项 README 及最终复验报告。

16 项最终源码及独立证据已经在 [main 集成提交 e7df920af](https://github.com/juglanshutao-sudo/codex-random/commit/e7df920af3f9c57a88b87d2d8b68592818f49e4a) 核对。随后更新交付状态和本报告。合格探索 4/4，合格需求驱动 6 项（要求至少 4 项）。

[16 项目录树与评审文件的远端核对回执](evidence/main-code-receipt.json) · [整批测试输出](evidence/test-suites.txt) · [展示入口桌面截图](evidence/gallery-desktop.png) · [手机截图](evidence/gallery-mobile.png)

独立审查发现在浏览器中打开中文 Markdown 时缺少字符集声明。入口的本地服务现在以 UTF-8 HTML 显示说明、源链接和批次表。重新解压已提交版本，实际运行根目录 start.py，在两种视口检查中文报告、16 项搜索、类别过滤及三个交互作品入口，均可正常操作。
