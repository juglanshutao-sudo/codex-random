# 批次交付复现审计

2026-12-03 UTC，/root/releaseaudit。审计开始时 P07 正在修复终审发现，P16 正在完成 V3。以下结果固定到实际检查过的提交，审查结论另以各项目具名报告为据。

## 从单个项目启动

在 Linux x86_64、CPython 3.12.14 上，从提交 `92043e2f0` 使用 `git archive <提交>:<项目路径>` 将 16 个项目分别解包到临时目录。每份副本单独运行，没有仓库根、Git 历史、其他作品或批次资料。P16 后来冻结 V3，又从 `7c5a5ccc9` 单独导出复跑。下面采用 P16 的后一次结果。16 个 `project.json` 的演示文件均存在，所查项目 Markdown 中的本地文件链接均能解析。

执行了 README 标为 shell 的代码块内 186 条命令，另重跑了当时项目元数据中的 30 条检查。按文档保持块内工作目录，固定的 /tmp 输出重定向到每个项目自己的临时位置，交互式对局输入 moves、hint、quit。182 条 README 命令退出 0。P06 的问题剪辑单、冲突剪辑单及其交接核查均按说明退出 1 并给出不完整状态。P13 的第二次恢复操作按说明退出 1，并报告已使用的句柄。30 条元数据检查全部退出 0。

| 项目 | README 命令 | 元数据检查 | V1 冻结提交 | V1 哈希条目 | 本次末阶段哈希条目 |
| --- | ---: | ---: | --- | ---: | ---: |
| P01 | 8 | 1 | b7515a0366 | 21 | 21 |
| P02 | 8 | 1 | b7515a0366 | 33 | 48 |
| P03 | 15 | 1 | b7515a0366 | 12 | 16 |
| P04 | 5 | 1 | b7515a0366 | 12 | 13 |
| P05 | 6 | 4 | b7515a0366 | 4 | 16 |
| P06 | 12 | 2 | e3c2b921a1 | 22 | 42 |
| P07 | 19 | 2 | 3f215186c8 | 30 | 31 |
| P08 | 8 | 2 | e3c2b921a1 | 18 | 36 |
| P09 | 13 | 3 | 3f215186c8 | 12 | 16 |
| P10 | 8 | 3 | d5af461b23 | 16 | 18 |
| P11 | 15 | 3 | d5af461b23 | 26 | 34 |
| P12 | 10 | 1 | 7b4e242cfc | 27 | 45 |
| P13 | 12 | 3 | cc844099ce | 19 | 38 |
| P14 | 11 | 1 | 03dae2a41e | 20 | 31 |
| P15 | 10 | 1 | 15c116c20a | 16 | 29 |
| P16 | 26 | 1 | 03dae2a41e | 19 | 36 |

每条 V1 SHA-256 均与表中历史提交匹配，共 307 条。复核 V2 清单、P07 的 V3 清单及各项本次末阶段清单也均匹配。末阶段在 P07 为 V4，其余为 V3。11 项发布独立 V0 清单，校验到 36 条记录。P03、P04、P05、P14、P15 采用阶段文档或原始日志嵌入摘要，所列探针、原始输出或核心源码摘要在各自首次冻结树中找得到。P09 的阶段说明位于 `evidence/stages.md`，P12 的四份记录位于 `evidence/v0/record.md` 至 `evidence/v3/record.md`。其余项目的阶段说明在目录顶层。

独立 ZIP 或项目目录足以启动软件、打开演示并读取阶段记录；旧阶段源码可从表中历史提交提取。例如 P15 的单项目包可这样生成并检查 V1 清单，从任意包含该提交的仓库执行。

```sh
out=$(mktemp -d)
git archive 15c116c20a:projects/prefix-loom-join--513aa26c7a--p15 | tar -x -C "$out"
(cd "$out" && sha256sum -c evidence/v1.sha256)
```

## 可复现条件与资料入口

- P04 运行时需要 NumPy，审计使用 2.3.5。P05 的 Git 对照测试需要 POSIX 和 Git 2.29+。P07 的主程序仅用 Python，完整处理器对照需要带 citeproc 的 Pandoc。去除 PATH 中的 Pandoc 后，直接运行 `tests/particle_matrix.py` 会因找不到 pandoc 退出 1；unittest 中部分对照可以跳过。P09 的印制目录模式需要 POSIX 文件锁和符号链接。直接打印发布的两个独立 SVG 或使用 ZIP 模式也有说明。
- 按需复做额外评审时，P06 终审图片探针使用 Pillow，P08 的第三方对照需要 PyBIDS，P10 的独立音频测量使用 FFmpeg，P14 的独立渲染探针使用 Inkscape。完整运行批次检查须安装相应运行与检查依赖。作者或评审未实测的实体打印、设备、临床或生产场景沿用各项目的范围声明。
- 批次 16 份 brief 的项目路径与项目元数据相符。16 项各含至少三个有名称、URL 和能力说明的参照，共 49 条。P01–P04 列出可检验假设，P05–P08、P10–P16 说明所依据的工作流或研究需求，P09 写明纸牌体验目标、分叉证据和三个设计参照。README 保留本项目所用参照及条件。元数据的 brief 指向仓库级批次目录，仓库中相对路径有效，单个项目 ZIP 需另取批次资料，入口为[本批 16 份 brief](briefs/)。
- 检查 49 条原参照和 P05 的额外需求来源，共 50 个地址。P05 的需求教程与 P06 的 Avid 手册直接打开时受网页读取服务限制，按同一 URL 查到官方页面内容，Avid 参照可定位到手册第 940 页。P08 brief 的 stable 地址与 README 的 1.11.2 固定地址在检查时均解析到 1.11.2 的继承规则。[Software Heritage 引用教程](https://www.softwareheritage.org/how-to-archive-reference-code/) · [Avid 编辑指南](https://resources.avid.com/SupportFiles/attach/Media_Composer/Media_Composer_v2025.x_Editing_Guide.pdf#page=940) · [BIDS 1.11.2](https://bids-specification.readthedocs.io/en/v1.11.2/common-principles.html#the-inheritance-principle)

## 已反馈的修正及阶段状态

- P14 的旧 Pixar PDF 实际跳到技术资源总目录。已检查提交 `63aff71b6` 中的 brief 和 README，现同时提供出版 DOI 与作者版论文。P14 的 V3 文件清单包含修正前的 README，可在 V3 冻结提交 `d735721d8` 验证。[出版记录](https://doi.org/10.1145/280814.280826) · [作者版论文](https://research.pixar.com/docs/1998.SiggraphPapers.DKT.pdf#page=1)
- P05 的旧 swh.model.cli 文档向自动读取返回 Anubis 拒绝。已在官方镜像的固定提交逐行读取单文件和目录的实现。提交 `32aacfc68` 已替换 README 和 brief 的链接；P05 V3 清单中的 README 可在 `a32803586` 校验。[固定源码第 64–107 行](https://github.com/SoftwareHeritage/swh-model/blob/731ffbf755330a048a02612c19db5188da9188c5/swh/model/cli.py#L64-L107)
- 首轮抽取时，16 个项目元数据仍显示 V1、独立审查中。发布者应在实际签发后同步最终版本和状态，保留曾退回的具名报告。截止本次补查提交 `f1dbefe4f`，P01–P04 可见文献、方法、复现三类终审，P05、P06、P08–P16 有独立最终报告。P16 V3 的 26 条文档命令、15 组 unittest 和 36 条文件摘要均已核验，终审报告已提交。[P16 终审](../../../projects/branch-reply--513aa26c7a--p16/reviews/independent-final.md)
- P07 V4 在同一冻结点能复现其 19 项检查，原先的副作者粒子反例已关闭。独立复验另查到三篇同年引文选择全组/子组时的显示及修订影响差异，V4 整体终审仍未通过。后续版本及签发以新的独立报告为准。[P07 V4 复验](../../../projects/author-year-lens--513aa26c7a--p07/reviews/independent-v4-final.md)

## 附记 · P07 V5 的交付条件

从 `c497670799399c27dfac4d7faf62ec416691745c` 单独导出 P07，在 Python 3.12.14、Pandoc 3.1.11.1 环境运行 README「快速运行」的四条命令和「多篇同时消歧」的三条命令，全部退出 0。实际完成分析、修订比较、JSON 导出和重开。三篇全选与两篇子集的首条分别显示 `Lee, Jim Roy, Meer 2020` 和 `Lee, Roy, Jan van Meer 2020`。执行 `sha256sum -c evidence/v5/SHA256SUMS`，40 项全部匹配。[V5 运行说明](../../../projects/author-year-lens--513aa26c7a--p07/README.md) · [V5 文件清单](../../../projects/author-year-lens--513aa26c7a--p07/evidence/v5/SHA256SUMS)

V5 默认分析和比较需要 PATH 中带 citeproc 的 Pandoc。报告实际记录引擎、处理器版本和样式 SHA-256。整组示例的轨迹标为 `field-projection`，中文姓氏配拉丁给名的输入标为 `style-replay`。移除 PATH 中的 Pandoc 后，默认分析以 2 退出，原输出文件字节保持一致；显式 `--engine local` 以 0 退出，文本提示“未经 citeproc 核对”，JSON 标为 `unverified-estimate`。同一环境用 `show` 成功重开两种引擎各自保存的报告。本附记记录交付复现，V5 算法终审由独立评审方签发。
