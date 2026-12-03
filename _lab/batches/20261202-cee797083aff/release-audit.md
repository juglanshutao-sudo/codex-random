# 20261202-cee797083aff 批次交付核对

核对人 `/root/releasecheck`。16 个项目的负责人为 `/root/p01` 至 `/root/p16`。在 `35c2cda4` 核对全部 V3 记录、复验基线与交付入口，在 `8fa67482` 核对公共整合。16 项均通过本次发布检查。专业实验和各作品的独立复验记录见[分项评审](reviews/)与[运行回执](entry-checks/)。

## 槽位、选择与交付入口

- [候选池](selection.json) 共 24 项，16 项立项、8 项备选。入选项有 6 类，分别为 F 4、C 4、G 4、A 2、B 1、D 1。逐项比对 `selection.json`、项目 `brief.json`、`project.json` 与同号登记。16 份 brief 均与相应候选记录一致，项目号、路径、负责人、题名、类别与核心机制跟登记一致。序号为连续的 1630 至 1645，每个槽位拥有独立目录和唯一项目号。[初始登记记录](https://github.com/juglanshutao-sudo/codex-random/tree/020f59118c867ff2003fb1f02f0c60a91e8e9dd3/registry/20261202-cee797083aff)
- P01 至 P04 的研究问题分别检验洗牌观察量、估计量误差、自组织列表策略与分区边际识别性。在四个项目的原始数据、基线和反例上分别索引到了理论、方法和独立复现记录。P05 至 P08 的需求依据分别为 ITRDB 样芯、实战棋谱、IGRA 探空和 EBSD 实测扫描。每项记录都写明已有实际流程、作者推断的增量价值及所用数据。
- 各项目的 `run`、`demo`、中文 README、迭代/实验材料均存在，16 个 `demo` 均为本项目内的 Git 文件。扫描项目 README 和 SOURCES 中的仓库相对链接，未检出缺失目标。14 项使用本地脚本或命令，另两项 P13、P16 使用静态服务。批次另为 P14、P15 保存浏览器阅读验证。脚本回执给出了冻结提交、退出状态和标准输出摘要。[作品入口](gallery.md) · [浏览器实测](entry-checks/browser.json)

## 来源、运行环境与修正

| 核对对象 | 实际核对结果 |
|---|---|
| P05 两处年轮站点 | 从原文件重算 CA533、CA635 及 CA635 NOAA 整表的 SHA-256，三者与项目归档记录逐一相同。项目列出研究者、DOI、样本范围及访问日，两个 ISO 摘录均未指定单独的命名许可证。NCEI 向贡献者说明此类数据供公众无限制使用。[来源及条件](../../../ringwidth-chronology--cee797--p05/SOURCES.md) · [NCEI 贡献说明](https://www.ncei.noaa.gov/products/paleoclimatology/contributing-data) |
| P06 棋库与对局窗口 | 随包 chess 1.11.2 核心源码 SHA-256 为 `1fde6a8e932508d14b31f6a584497b49c2969fc3c7cdc675347f819f0d667a5b`，与项目说明一致，有 GPL-3.0-or-later 说明和 COPYING。真实对局保存一个起始局面及随后十个半回合，完整测试集合按需另行取得。项目对第三方棋谱库的授权边界有明确说明。[来源](../../../repetition-witness--cee797--p06/SOURCES.md) |
| P07、P08、P12 资料 | 重算 P07 的 1 月与 5 月两次放球原字节，SHA-256 与项目所列相同。P08 的原料和派生产物说明署名 Jarle Hjelen 和 Håkon Wiik Ånes，说明原样更名且附 CC BY 4.0。P12 的固定版本 UCD 数据与测试语料附 Unicode 许可，压缩规范及测试文件内标出 17.0.0。[NOAA IGRA 原始记录](https://www.ncei.noaa.gov/metadata/geoportal/rest/metadata/item/gov.noaa.ncdc%3AC00975/html) · [orix-data](https://github.com/pyxem/orix-data/tree/main/sdss_ferrite_austenite) · [Unicode 许可](../../../normalization-splice--cee797--p12/data/LICENSE.txt) |
| P13 嵌入字体 | 初检发现排练包已嵌入第三方字形，说明缺少出处。在 `4e78f10f` 复验三份 PDF，`pdffonts` 分别读回 155、155、162 条嵌入子集记录，共四个字重。Noto Sans CJK SC Regular/Bold、Noto Serif CJK SC Bold、DejaVu Sans Mono Bold 均与新增说明吻合。项目内提供 Noto OFL 和 DejaVu/Bitstream 许可。三件 PDF 的 Git blob 均与修正前相同。[项目说明](../../../next-neighbors--cee797--p13/README.md) · [OFL 关于文档嵌入的说明](https://openfontlicense.org/ofl-faq/) |
| P14、P15 构建回执 | 初检发现重建后的 PDF 摘要与发布文件摘要共用一个含糊字段。`e93626bf` 的回执已区分发布物、执行后文件的长度与 SHA-256。重新散列发布文件，对应 P14 `589046a2…`、P15 `50e8ca9c…`，均匹配 `published_demo_sha256` 和各自艺术复验记录。[P14 回执](entry-checks/P14.json) · [P15 回执](entry-checks/P15.json) |
| P15 字体路径 | 初检发现构建器只读 Debian 默认字体目录。自 `71780d87` 的项目树逐一导出 Git blob，在隔离位置执行两次 `./run.sh`。第一次使用默认值，第二次把 `NOTO_CJK_DIR` 指向含空格和中文的新目录。两次均退出 0，标准错误为空，`edition/` 内六件文件与发布树逐字节一致。用粗体冒充常规字体、指定缺失目录均退出 1，分别显示错误字体面、缺少的文件及设置变量的提示。[字体约定](../../../ferry-counterpart--cee797--p15/README.md) |

P07 初稿保留了 NOAA 的机构、DOI 和数据范围。核对 NOAA 的引用记录后，作者于 `575ff236` 加入七位作者、2016 年出版信息、668 次放球的使用范围、两个摘录的行号，以及数据首次获取日和元数据核查日。逐项与 NOAA 引用格式和项目原始样本核对通过。[项目引用](../../../sounding-column--cee797--p07/README.md) · [NOAA 引用记录](https://www.ncei.noaa.gov/metadata/geoportal/rest/metadata/item/gov.noaa.ncdc%3AC00975/html)

逐个扫描已跟踪的项目源码、脚本和文字证据。P06 的 README 在可选语料验证示例中先创建临时环境、下载输入再运行。P15 的临时输出目录由读者指定。P01 与 P03 的历史失败回溯记录了作者工作树路径。项目未跟踪 `__pycache__`、编译字节码、嵌套 Git 仓库或指向作者目录的符号链接。P11 需要 POSIX 内核行为，排练包的可选浏览器实操使用说明中列明的 Chromium 和 Playwright。

## 冻结与整合

- 在 `35c2cda4` 逐项核对 `review`、`demo`、可选 `preview`、`verified_source_commit` 与评审名单，每个被审提交均为冻结树祖先。批内有 261 个项目 `evidence/` 跟踪文件，24 份主角色评审和一份额外无题盲读。14 份脚本回执的发布文件长度与完整 SHA-256 逐项吻合，全部命令退出 0。P13 与 P16 的浏览器回执均为 HTTP 200，页面错误列表为空。
- 以每次同步后的交付分支为共同祖先检查差异。初检基线是 `24a96d49`，源码冻结基线是 `1d111968`，公共整合以 `96c4d551` 为基线。最终差异涵盖本批 16 个项目、批次核对目录、根 README 入口与两份公共派生索引。
- 对比 `96c4d551` 与 `8fa67482` 的 `_lab/catalog/projects.json`，原有 1,247 条记录逐字段一致，新增的 16 条路径恰对应本批 16 项，总数 1,263。逐项重算规范 `project.json` 的 SHA-256 并比对总索引中的 `source_sha256`，另比对题名、机制、类别、关键词、版本、状态、项目号、批次号、运行、演示与审查字段，16 项均吻合。
- 独立执行 `python -B _lab/catalog/build.py --check` 与 `python -B _lab/batches/20261202-cee797083aff/gallery.py --check` 均退出 0。核对批次说明、交付报告、画廊、16 个独立终审入口及本报告的相对链接，目标均存在。远端整合和登记回读由批次主智能体核实。[批次交付报告](report.md) · [全仓索引](../../catalog/README.md)
