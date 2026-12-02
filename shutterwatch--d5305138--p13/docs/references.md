# 一手参照、真实阅读范围与取舍

作者 `/root/p13`。首次阅读在原 1.0.0 设计阶段；环境替换后于 **2026-12-02** 又通过网页读取工具重新打开以下正文。这里记录阅读与设计借鉴，不声称下载或实际运行了这些游戏，也不将链接当作需求调研配额。无需外部素材运行本项目。

## 1. Harmonist — Yon / anaseto

实际打开并阅读作者页 [Harmonist](https://anaseto.itch.io/harmonist) 的游戏说明、Features、平台与许可证栏；重读原存档仓库的完整 [harmonist.6](https://github.com/anaseto/harmonist/blob/master/harmonist.6)，包括 DESCRIPTION、OPTIONS、回放按键和 FILES。GitHub 仓库明确于 2023 年归档，手册日期为 2021；作者页指向后续 Codeberg 开发，不能把旧手册叫作当前版本规范。

阅读所得：作者把光、声音、材质、朝向与精简物品管理放在核心；旧手册明确动作记录、回放逐帧、配色选项与 XDG 文件位置。我们的对应决定是用稳定 ASCII 映射地面、提供一套权威行命令、把动作记录作为正式可用功能，并让回放能够回看玩家当时的知识。区别是本作采用明确编写的任务结构、跨关证词与社会支持；不借用其地下城、角色或魔法装备。

许可核对：所读旧手册顶部为宽松 ISC 风格授权文本；恢复时作者页当前列代码 BSD 2-Clause、素材 CC BY 4.0。二者属于不同版本资料，不能相互代替。**本项目未复制其中代码或素材**，只是引用来源与概念比较。

## 2. Invisible, Inc. — Klei / James Lantz

实际阅读 [Klei 官方游戏页](https://www.klei.com/games/invisible-inc/) 的 About 与扩展内容说明；重点完整重读技术设计师第一人称文章 [Game Design Deep Dive: Alarm systems in Klei's Invisible, Inc.](https://www.gamedeveloper.com/design/game-design-deep-dive-alarm-systems-in-klei-s-i-invisible-inc-i-)（James Lantz，2015-06-01）的 Who / What / Why / How / Result。

文章说明：初期过多警报等级和随机后果影响规划，改为更清楚的阶段与预告；时间压力要与既有系统产生取舍，规则的虚构语境和教程也影响公平感。我们的决定是把期限限定在接应车与广播后的具体事件，用清晰拍数、30/10 拍提示和“一拍撤离”的前置校验解释后果。第五关还允许预备机械货梯；压力不只等于调高守卫数量。没有复制其六级警报、任务或角色。

版权：Klei 游戏与文中图像仍归各权利人；文章作者为设计师本人，属于一手经验，刊载平台不是独立实验验证。本项目不含文章长引文、图像、商标资产或商业游戏代码。

## 3. Cogmind — Kyzrati / Grid Sage Games

实际重读 [官方 FAQ](https://www.gridsagegames.com/cogmind/faq.html) 的玩法、时间成本、操作、动态深度与 ASCII 说明；完整读 [Audio Accessibility Features for Roguelikes](https://www.gridsagegames.com/blog/2020/06/audio-accessibility-features-roguelikes/)（2020-06-30）的 Visible SFX、Audio Log、Features、Challenges、Options、General Audio Settings。

阅读重点是声音来源、音量与距离的区别、日志与真实音频信息的对应，以及大量重复信息怎样妨碍判断。对应决定：这里没有必需音频；只有物理声场确实抵达玩家的事件才进入文字反馈，包含事件坐标、抵达强度和时间。声音不是实时追踪。行动按不同拍数推进，每拍重算感知。我们采取较明确的格子定位，属于本作主动的信息规则，并非声称完全模拟人耳或照搬 Cogmind 的精确日志语义。

版权：文章、视频、游戏资产归作者与相应权利人。本项目未复制图、音频、粒子、字体、代码或战斗内容。预览使用本机字体生成，本仓库不分发字体文件。

## 比较之后的原创空间

三个来源提供的是可靠的设计问题：如何让位置/光/声音可读，如何让期限能被规划，如何让无音频操作保留决策信息。本作具体组合为档案馆的八项任务、有限装备、负重返程、共用电路、带年龄的本地报告、支线支持和三结局。所有地图格子、人物关系与档案文本均由本作者创作；没有依照截图描摹某一参照关卡。

## 恢复时阅读证据

2026-12-02 的实际工具读取返回了：旧手册完整 101 行代码（含许可头与 DESCRIPTION/OPTIONS/FILES）；Lantz 正文从作者身份到 Result；Kyzrati 正文从 Visible SFX 到 General Audio Settings，特别包括 Challenges 中的信息等价与重复日志讨论；FAQ 与 Klei/itch 作者页亦有完整正文。设计期原读取仍是历史记录，本次重读用于确认来源与许可差异。网页未保存为整篇副本，避免将外部版权内容纳入作品；上方精确 URL 足以重新定位。


## V3 对原阅读的具体延伸

1.1.0 继续使用上述已实际阅读的一手资料。Harmonist 的动作记录思路延伸到报告队列、岗位和过期时间的完整存档；Klei 设计师对可规划阶段的讨论对应“2 拍送达、8 拍扩大、18/24 拍过期”的明确规则；Cogmind 的听觉信息等价问题对应只收录实际听见的 `intel`，不凭空把隐藏守卫的最新状态显示出来。这些具体协作算法、阈值、地图、案例和对照分支由本作者设计，不声称来源游戏使用同一算法。V3 没有新增外部素材或复制来源内容。
