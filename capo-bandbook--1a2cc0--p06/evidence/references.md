# P06 capo-bandbook · 乐队双谱夹

## 需求证据

一位兼任领队的吉他手说明，他需要看变调夹对照表、另行下载各调文件并标记夹位，同曲留有五份文件。单个案例支持双谱同源的方向，不能当作使用量统计。[使用者原帖](https://www.reddit.com/r/worshipleaders/comments/17yqulg/onsong_vs_songbook_pro/)

## 三个直接参照

1. ChordPro 的真实文件格式将和弦放在所属音节之前，示例《Swing Low Sweet Chariot》同时包含副歌段落与演奏提示。可借鉴文本导入、和弦与歌词对位。格式规定源文件的 key 是书写调，源 capo 决定实音调，C 按法夹二品对应 D 实音。[官方示例](https://www.chordpro.org/chordpro/chordpro-introduction/) · [capo 规则](https://chordpro.org/chordpro/directives-capo/)
2. OnSong 面向键盘手和吉他手，选定乐队实音调后可改变吉他夹位，同一段音乐保持实音不变。可借鉴独立的定调和夹位控件，以及角色清楚的双谱。[OnSong Capo](https://onsongapp.com/docs/features/capo/)
3. LinkeSOFT SongBook 支持将临时转调存入曲目表、保留原文件，分开设置移调和夹位，升降号也可统一。可借鉴保留源谱与可重复导出的做法。[SongBook 操作手册](https://www.linkesoft.com/songbook/windows.html)

## 可发布样本

传统美国黑人灵歌《Swing Low, Sweet Chariot》，1909 年 Fisk University Jubilee Singers 的录音、1919 年出版谱均可核查。可自行制作一个 D 调短合唱排练段，在 .cho 文件注明为本项目独立简配、链接历史来源和官方格式示例。也可只取公共领域副歌开头，以四个和弦标出后续器乐小节，避免误称重新简配为官方文件。[国会图书馆历史乐谱](https://www.loc.gov/item/2009536941/) · [历史录音](https://www.loc.gov/item/jukebox-128141/) · [官方格式示例](https://www.chordpro.org/chordpro/chordpro-introduction/)

## 功能与验证

导入或粘贴单首 .cho/.chopro/.chordpro/.pro/.crd，输入实音主唱调、吉他夹位。显示两份带对位的逐行谱和两种 .cho 导出，键盘谱 capo=0，吉他谱 key=按法调且 capo=选择夹位。显示原文件书写调和原夹位。升降号、斜线低音、后缀、纯歌词、副歌和文本提示各自正确。对缺失 key 的歌显式补选源调。对无法可靠换算的指令、调制或记谱体系，给出可操作的提示。

验算：源 key=C, capo=2, [C/E] 与 [G7]，目标实音 E♭、夹三品 → 键盘 [Eb/G] 与 [Bb7]，吉他 [C/E] 与 [G7]。目标不变、夹位换为 1 → 吉他 [D/F#] 与 [A7]。歌曲导出重新导入后，两份产物恢复同一实音。

核对日期 2026-12-02（文档与使用者原帖，未运行这三项商业/参考程序）。能力对照重点为 ChordPro 的 key/capo 元数据和音节锚点、OnSong 的固定实音与吉他调形、SongBook 的临时转调与原稿保全。范围差距包括 ChordPro 的完整绘谱格式、OnSong 舞台控制、SongBook 曲库。来源文章说明了单个排练者的流程；双文件和打印夹为本项目推断的解决方式。

[ChordPro CLI 原生 decapo](https://www.chordpro.org/chordpro/using-chordpro/) 文档专门举出贝斯手随变调夹吉他合奏的场景。[官方 Preview Tasks](https://chordpro.org/chordpro/chordpro-gui-tasks/) 提供半音步数、随调号和统一升/降号的拼写选择。本项目 V1 以目标调的字母级数拼写，未提供统一升降号选择。

V3 实测能力与参照差距（2026-12-03）。ChordPro 的入门原谱实测 17 行均成功导入并保留副歌与演奏提示，源 capo=2 的独立样例则分别导出两谱。程序支持固定调与常用 ChordPro 的严格子集，大型 songbook、动态转调和插件指令超出当前范围。OnSong 的固定实音及独立夹位以三品和一品实核，分别得到 C/E 和 D/F# 的按法，同为实音 Eb/G；舞台脚踏与实时乐队同步仍由原有演出软件承担。SongBook 的升降号统一已加入 CLI，读回结果见 v3-spelling.txt，曲库和播放列表管理仍由使用者已有的工具承担。依据为参考产品官方文档及本项目实测。
