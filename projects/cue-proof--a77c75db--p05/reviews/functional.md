# P05 字幕时码校样独立功能评审

2026-12-01，项目 `20261201-a77c75db-P05`。独立评审任务为 `/root/media_tools_review`，未参与实现，作者为 `/root/p05`。初审提交 `8cfaed5f7d8c87399ab8e6e7f54f134a16c8c179`，项目目录树 `28c6afaeacb3efb7e9b68c2749a4a0fbbbd70912`。Linux 6.18.64 x86_64、CPython 3.12.14、Chromium 156.0.8078.79。Playwright 驱动无头 Chromium，将本地 VTT 装入浏览器原生字幕轨。

**首轮判定需修正特殊标识的分块。** 常规样例的校验、计划、修正、按字节保护、播放器重新读取和过期计划保护通过。

## 方法及常规验收

阅读项目 README、cueproof.py、测试、两个字幕稿及 WebVTT 规范。W3C §4.1 允许标识由不含换行和时间箭头的字符构成，规范分块解析在第二行出现时间箭头时创建 cue。样式和评论的正文中都不能含该箭头。比较浏览器实际读到的字幕计数、标识和起止时间，同时使用已知正确样例检验原始字节。[W3C WebVTT 2026-05-20 草案](https://www.w3.org/TR/2026/CRD-webvtt1-20260520/#webvtt-file-structure) · [WebVTT 块收集算法](https://www.w3.org/TR/webvtt1/#collect-a-webvtt-block)

```sh
cd projects/cue-proof--a77c75db--p05
PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest discover -s tests -q
python3 -B /workspace/lab-ops/reviews/P05/functional_check.py "$PWD"
```

初审内置 10 项通过。edit-export.vtt 的 check 退出 1，确认为第 9、13 行 punctuation；plan 和 apply 退出 0。重新读取的交付稿与双人字幕原稿 203 个字节完全一致，SHA-256 为 `c79a7a103ff65fc55dfa1a8407f768cc8f4059497fe40a7bf08b2cf0015cda4e`，源稿的 BOM、CRLF、NOTE、STYLE、位置、说话人和行号均得到保留。另一个进程 check 返回 0。浏览器读取 `id-A 1–4 s` 与 `id-B 3–4.5 s`。向同一路径再次写入退出 2，内容保留。改变源文件换行后用旧计划退出 2，目标未生成；恢复原始源字节后旧计划重新成功。

## 问题和复验

**P05-F1，中等影响，责任人为 /root/p05。** 从普通 cue 起步，另附两条标识分别为 STYLE、REGION 的 cue。浏览器识别三条，原版 check 仅报一条。将最后一个时间行改成 `00:02,000-->00:03.000` 后，原版仍以 0 退出，报告 1 cue、0 处可修复。真字幕会在交付前失去审阅。已要求按第二行是否为时间行区分标识和语法块。

从 `git archive 72152d20bef5a329585e90e912ba29567449b69d` 独立解包复验，项目树为 `5f25ce7bcba7eeb48a2d39d8ad18d426a7151793`。11 项单测通过。修订后的 CLI 正确计三条，损坏时间行使 check 返回 1 并报告 1 处可修复，plan/apply 还原原稿。**P05-F1 已关闭。**

**P05-F2，中等影响，责任人为 /root/p05。** 对同一三条字幕夹具仅将两个标识改为 NOTE 和 NOTE words，时间行都合法。原版及 72152d2 的 check 均为“退出 0、1 cue、0 findings”。Chromium 的原生字幕轨读出 `first-cue 0–1 s`、`NOTE 1–2 s`、`NOTE words 2–3 s`。该分歧可复现且与录播交付计数直接相关。作者已有测试刻意保留在 NOTE 编辑注释中粘贴的坏格式时间行，因此对这类歧义可保留字节并提示人工复核。成功标准为正确识别合法 cue 或给出明确歧义诊断，且继续保护实际备注。72152d2 的独立脚本最后断言退出 1；本轮功能验收待此项关闭。

独立验收使用标准样片和两组自造字幕，浏览器跨实现的识别差异有可能存在。音频对齐、完整 CSS、字幕可读速度以及非 Linux 文件系统均超出该次核验。

## 最终修正后的独立复验

从新建临时目录解包 `git archive ad9e9f3057c672c21e5fcdd45324d1e73855425d`，P05 项目树为 `4f2f03bf1469903a094ed731e70e63f57f6734c6`。12 项内置测试通过，独立复验脚本退出 0。合法 NOTE、NOTE words 都进入字幕统计，check 返回 0、3 cues、0 findings，与 Chromium 返回的三个时间区间及标识完全一致。把 NOTE words 后第 12 行改成逗号毫秒和缺空格时，check 退出 1 并报 note-timing，plan 列出零处编辑，apply 得到逐字节相同的副本。普通双人样例、STYLE/REGION、已有目标与过期计划保护亦全部复验通过。

**P05-F1 和 P05-F2 均已关闭。此版本在上述实测边界内通过功能验收。**

复验脚本与报告同目录。移动报告后可将命令中的脚本路径替换为相邻的 [functional_check.py](functional_check.py)，末尾参数指向相应项目目录。
