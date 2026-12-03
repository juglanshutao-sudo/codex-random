# 20261202-aab35e60dc · P05、P06、P07、P08、P15 独立终审

评审人 `/root/r_practical`，2026-12-03。五个 V1 反例均已在 V3 的正常入口复验关闭。P08 另通过了跨仓错峰、负水、恰好零水以及无恢复时点的组合检查。P15 两种宽度的现场重渲染与 V3 留档图片逐字节相同。

本次在 Linux 独立运行输入、校验输出和恢复流程。P05–P08 从工作目录重算的 Git 树与下表完全一致。P15 按冻结树逐个核对了全部 23 个 blob。工作目录另外保留 V1 的两张 `evidence/screens` 图，本次采用 V3 的 `docs/evidence`。未编辑产品文件。

| 项目 | V3 项目树 | 关闭范围 |
|---|---|---|
| P05 BIM 两轮协调议程 | `348a95ae3d5f9ddf7919b7d65ca75fc26114934c` | 错放 markup、已有议程保护、空包与附件来源追溯 |
| P06 SFZ 乐器交付包 | `fe7fb50786b4b07121a611b6e52e3c0238104a42` | NFC/NFD 同名碰撞、Linux 归档与收件恢复 |
| P07 补纸槽的浆量单 | `ef8cb74eb23e11bf7aa63391e17bbbb6aecef140` | 超框拒签、轮廓重叠、修正后签单和数字比例 |
| P08 骨料仓的逐盘水量回算 | `9ad064dea9032a1e59731ff0a05b5ecd2d71030a` | 发布/可用时点分离、多仓共同首个可计量时点 |
| P15 图书发行地域声明核对 | `f1c979c62c3fb6ee9f283c0fe085ad6f92d2242b` | 缺标识与权类分列、需处理筛选、双码含义、移动导航 |

## P05 · 已关闭

取 buildingSMART 原仓相同“User assignment”样例的 2021-03-08 和 03-16 两版。分别验得原包 Git blob `b7475a4aced0d9ea263ce32bbb6b49eb2f68e399`、`f9a6b33d53f73fffeb29a8d73756a63e29db471d`。从 `python3 -m bcf_rounds` 以小写负责人过滤，得到同一 Topic 的视点和截图两项 `file_content_changed`。逐项运行 `python3 -m bcf_rounds.trace … C1/C2`，再从原 ZIP 读取四个对应成员，独立计算的 SHA-256 均与报告一致。互换实物包再次回查 C2，程序退出 2，并指出条目号、Topic GUID 和版本顺序。[buildingSMART 官方样例](https://github.com/buildingSMART/BCF-XML/blob/f18516f596bf3dbfe83c8178166c1a3b7b60fe9f/Test%20Cases/v3.0/Markup/User%20assignment/User%20assignment.bcf)

独立把新版题目的 markup 移到 ZIP 根，其他内容保留，然后以已经生成的输出目录执行比较。程序退出 2，指出坏包、`markup.bcf` 及应有的 `topic-folder/markup.bcf` 位置。前一轮两个结果文件的摘要均未改变。构造只保留根级元数据的空导出，比较成功，新题数为 0。用好包替回坏包重新比较，恢复上述两项变化。项目内 17 项测试全部通过。

依据覆盖正式格式样例、完整双轮附件追溯和异常交换包恢复。官方历史版本来自同一测试套件，跨厂商真实会议及协调员现场使用仍无观察数据。

## P06 · 已关闭，跨平台结论归独立 CI

Linux 文件系统能并存两种拼写。独立生成两份内容不同的 WAV，在同一 SFZ 的第 1、2 行分别引用预组 `Café.wav` 和 e+组合符号 `Café.wav`。打包退出 1，错误同时列出两个名字、转义差异及两条源行，没有生成 ZIP。留下单个带重音名字后，依次 pack、check、unpack，目标 WAV 与原文件字节一致。项目内 13 项测试全部通过。

真实素材使用固定 sfizz 的 MeatBassPizz 上游映射与四份 WAV。实跑收件 CLI，五个上游 blob 和四处引用均通过。删除第三个 round-robin WAV 后，定位到 `Programs/pizz.sfz:18`，从归档恢复文件，SHA-256 为 `4759c37ef09b3a517a205e93a950b7939accc4c9bc09f1dfaa94cabbda3d154e`，再扫描与损坏前一致。另在新目录从收件库重新打包，产生的 ZIP 与发送件逐字节相同，SHA-256 为 `9e19a0c5f0a619384a8b0d543ebc83528f069b2a94c1ebb6a58712249f798a7c`。[sfizz 固定输入](https://github.com/sfztools/sfizz/tree/f5c6e29f23b8057867c08e88f5f6ac6738baa30b/tests/TestFiles/SpecificBugs/MeatBassPizz)

本项确认本地路径、防碰撞和可修复交付。macOS/Windows 的目标卷语义由主审另跑的平台工作流记录。此次未做扬声器试听或完整播放器音频渲染。

## P07 · 已关闭，实体投料尚无实测

在本次独立工单中复现原界限：2×2 像素工作框为 4×6 cm，单叶缺损 3 个像素。两叶草稿仍可查看 36/24 cm² 和约 56.25 mL；分别请求文字、CSV、JSON、SVG 签发，四次均退出 2，提示重复录入或同槽摆位，四个目标文件均未创建。移去重复叶后同一工单成功签发，18 cm²、约 28.125 mL。项目复验另外覆盖面积仅 5/16 cm² 却有相交轮廓的场景，平移 1 px 仍有轮廓相交，移 2 px 后两叶签出 20 mL，整套 17 项核心检查与布局、CLI 复验通过。

另从正常 CLI 读取 Futernick 的公开材料参数，原例重算得 150 cm²、1.632 g、163.2 mL。将交付的单页 PDF 以 254 dpi 独立栅格化，得到 1600×1251 像素。框左右描边的像素为 99–100、499–500，上下为 159–160、559–560；中心间距两个方向都是 400 px，即 40 mm。这验证数字样张范围和比例。实际打印复尺、原件摆位、干投料称量与试铸仍需现场数据。[Futernick 方法与算例](https://cool.culturalheritage.org/jaic/articles/jaic22-02-004.html)

## P08 · 已关闭

独立新建双仓、六个投料时点，配方中两仓分别为 100 kg SSD、吸水率均为 0%，设计水 2 kg，倍率 1.5。各时刻是同一 UTC 小时中的分钟。A 的首份检测在 01 分生效、02 分到期、03 分才公布；A-first 在 [04,06) 有效，含水 1%；B-heavy 从 06 分开始为 7%；A-wet 于 08 分出现，为 2%；B-dry 于 09 分取代 B-heavy，为 0%。

| 投料时点 | CLI 实际结果与核查 |
|---|---|
| 00 | A 的下一次“公布且生效”为 03，下一次实际 MATCH 为 04。整盘首次恢复为 09。 |
| 03、04 | A 在03分确为 EXPIRED、04分为 MATCH；B 仍无可用样，因此两盘均 HOLD。 |
| 06 | B 开始有效时 A-first 已截止，跨仓仍不可计量。 |
| 08 | 两仓均有有效样，但理论另加水为 `-21/2` kg，整盘 HOLD、`meter_water=null`。 |
| 09 | 首次 READY。原配方与倍率下 `meter_water=0`，干料残差和有效水残差均为精确零。 |

前五盘的 `next_ready` 均准确回指 09 分，保留 `A-wet`、`B-dry` 及精确零水量。逐仓 CSV 的 `next_ready_json` 与 JSON 内容一致。仅删除最后的 B-dry 再跑，各盘恢复均为 null。混合盘报告退出 3。公开 ACI 英制算例另用 CLI 实跑，湿砂/湿石/另加水分别为 1378/1957/236 lb。项目内 9 组测试全部通过。真实生产签发、样品代表性与计量设备误差仍在本工具核查范围之外。[ACI 原表，第 16 页](https://www.concrete.org/Portals/0/Files/PDF/E1-16v3.pdf#page=16)

## P15 · 已关闭

用独立单产品报文声明 NZ 为 02（非排他）、其他国家 ROW 为 01（排他），删去 RecordReference。真实 CLI 生成两行：NZ 保留 `non_exclusive`、AU 保留 `exclusive`，两行都有 `needs_action=true` 和 `missing_reference`。CSV 同样保留待处理标识；离线 HTML 内嵌记录与 audit.json 完全相同。把同一输入换成未闭合 XML 重跑，退出 2，既有三个输出的 SHA-256 均未变化。补回 `NZ-001` 再跑，两行均清除待处理标识，权类正确。项目内 21 项测试全部通过。

用 Google Play 的官方完整 ONIX 样本（SHA-256 `a1cf1f4e4d07f281b516d4135869419757e6cc7a937c6143f8d739548ba9b7b5`）与 Kobo 公开片段一起执行，得两个产品、四个国家、八行。Google 的 WORLD 均为 01；Kobo 的 US、CA、BR 由显式 01 命中，DE 由 ROW 03 命中。八行都有原声明路径，未产生待修状态。[Google Play Books](https://support.google.com/books/partner/answer/6374180?hl=en-GB) · [Kobo](https://kobocontentoperations.zendesk.com/hc/en-us/articles/23350305230875-Sales-Rights)

先看冻结移动截图，再用 Chromium 真实执行 390×844 和 1280×880。按“需处理”出现七行，切“缺标识”能从 NZ 非排他行定位到原文件 Product[1]。仅选加拿大权利冲突，页面显示 2/10；用键盘跳至 SHARED-17，正文直接解释“01 排他授权、02 非排他授权”，双向跳转可查看另一文件的同号记录；键盘焦点清晰，未出现水平溢出。390 宽首屏容纳筛选和冲突摘要，长证据需纵向滚动。新截两图与 V3 档案 SHA-256 分别完全一致：手机 `314cbfee331aecba701cab3d9f8f2486127c261f7c9cfae6176ed439c7b93899`；桌面 `2e6578952c649d575f6dd9a22bff910cab6dad77cbb40a91d4a6ed307690462b`。证据属于出版商元数据审校。未核合同或实际平台上架状态。

## 复验入口

在各冻结项目目录，P05、P06、P07、P08 均可运行 `python3 verify.py`。P06 另可运行 `python3 verify_sfizz.py --receive <发送件.zip>`。P15 的三组入口为 `python3 -m unittest discover -s tests`、`python3 tests/verify_google.py <官方样例.xml>` 及 `python3 tests/browser_report.py --chromium <Chromium路径> --shots <临时目录>`。上述评审使用临时输出以独立复核上一版的问题。
