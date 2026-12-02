# 字体点名册 · Font Rollcall

交付一套字体给排版同事前，检查哪些文件会争用同一个安装名称或同一个粗斜体按钮。输入字体文件或目录，输出可读清单与 CI 可保存的 JSON。无需安装待测字体。

## 运行

需要 Python 3.10+ 和 fontTools。实测 Python 3.12.14、fontTools 4.61.1、Linux。已装依赖时可全程离线运行。首次配置可用 `python -m pip install -r requirements.txt`，隔离环境可预先准备对应 wheel。

```sh
python rollcall.py samples
python rollcall.py --locale 3:0x0409 --locale 3:0x0804 samples
python demo.py
python rollcall.py --strict --json samples > report.json
python -m json.tool report.json
python -m unittest discover -s tests -v
```

将 `samples` 替换为自己的发布目录，或并列列出多个 TTF、OTF、TTC、OTC。集合内的字面从 `#0` 编号。目录按扩展名递归发现，多个输入共用一个冲突索引。命令只读输入。重定向请选择独立的报告文件。

演示先将原版 Noto Sans Thai Bold 的临时副本放入错误的安装名和样式槽，再打印三个指向具体字面的发现。换回原始 Bold 后，退出码回到 0。故障由演示注入，两个原样本都可单独核对。[演示实录](evidence/demo.txt) · [干净样本报告](evidence/clean.json)

## 怎样读报告

| 发现 | 复核位置与下一步 |
| --- | --- |
| `file.duplicate` | 多个文件的整文件 SHA-256 相同。清单保留全部路径，只检测一次；默认警告，严格模式阻止重复打包。 |
| `ps.collision` | 两个字面至少有一条 name ID 6 完全相同。检查是否误打包旧版或重复导出，在字体源工程核对 PostScript 名。 |
| `slot.overlap` | 两个字面的兼容名称 ID 1 和 OS/2 粗斜槽相同。检查是否应拆为两个兼容家族，并用 ID 16 建立排印家族。 |
| `style.bold` / `style.italic` | 核对 OS/2.fsSelection 的 bit 5/0 与 head.macStyle 的 bit 0/1。 |
| `style.regular` | OS/2 的 REGULAR 与 BOLD 或 ITALIC 同时设置。回到样式链接设置核对。 |
| `ps.invalid` / `ps.variants` | 前者指名称含非法字符或超过 63 个字符，后者警告各语言或平台的 PS 记录不同。 |
| `name.missing` / `name.decode` | 核对必要名称 ID 1、2、6 和原始编码。 |

每个字面保留 ID 1/2/6/16/17 的解码记录及平台、编码、语言编号。简表依次优先 Windows 美国英语、Mac 英语、Unicode 平台以及其他记录。排印名称缺省时回退至兼容名称。ID 16/17 可跨宽度和字重分组；四式槽只读 ID 1 和 fsSelection bit 0/5。OBLIQUE 可与 ITALIC 独立设置，单看 OBLIQUE 不改动四式槽。同一解析路径只扫描一次。不同路径如整文件 SHA-256 相同，会合并为一组副本。内容不同的字体继续比较，集合内每个字面使用独立索引；重新打包并修改过文件元数据的版本也会参与比较。

JSON schema 2 含 faces、files、findings、locale_views 和 input_errors。files 记录 SHA-256、路径和集合字面索引。退出码 0 表示已读字面无触发门禁的发现，1 表示错误级发现或严格模式下的警告，2 表示输入不完整或 CLI 用法错误。每条发现列出涉及的完整路径和集合索引，机器应按 code 聚合。可在 CI 保留 JSON 后按进程状态终止发布。

## 对照两个地区的样式归属

`--locale 3:0x0804 --locale 3:0x0411` 分别展开 Windows 简体中文、日语名称。每个地区列出 ID 1 家族、已占用的 Regular / Italic / Bold / Bold Italic 槽，以及相应的文件路径和集合编号。同一槽若出现多个内容不同的字面，可查 `slot.overlap` 的地区和完整成员。主审计始终覆盖全部可比较地区。

当该语言缺 ID 1、同地区多个编码给出不同家族或样式位矛盾时，地区视图给出无法确定的原因，并列出可核对的已有平台语言编号。缺少某地区名称本身不触发安装冲突。在系统 Noto Sans CJK 的 Regular 与 Bold 两个真实集合上，日语视图可确定 JP 及 Mono JP 共四个字面，简中视图可确定 SC 及 Mono SC 共四个字面。[20 字面实际报告](evidence/cjk-regions.txt)

## 需求、参照与范围

Adobe 记录过不同显示名共享内部 PostScript 名导致字体添加失败的情形。Apple 的字体参考也说明安装同名字体时可能仅一款可用。这是可核查的交付故障。预期改善是让制作者在安装前读取冲突双方和内部字段，演示复现的是文件冲突，未在 Apple 或 Adobe 客户端实际安装。[Adobe 排障](https://helpx.adobe.com/fonts/web/getting-and-using-fonts/font-addition-errors.html) · [Apple 字体名表](https://developer.apple.com/fonts/TrueType-Reference-Manual/RM06/Chap6name.html)

| 参照与实际查看方式（2026-12-01） | 项目取舍与差距 |
| --- | --- |
| 阅读 Microsoft OpenType 1.9.1 的 name、OS/2、head 表定义 | 依规范取五个名称和对应位，兼容槽与排印家族分开。工具检查交付所需的部分约束。[name](https://learn.microsoft.com/en-us/typography/opentype/spec/name) · [OS/2](https://learn.microsoft.com/en-us/typography/opentype/spec/os2) · [head](https://learn.microsoft.com/en-us/typography/opentype/spec/head) |
| 阅读 Apple TrueType Reference Manual 与 CoreText 注册文档 | 以所有 ID 6 记录作跨文件比对，输出证据；未模拟平台缓存、激活顺序、按进程注册。[CoreText](https://developer.apple.com/documentation/coretext/ctfontmanagerregistergraphicsfont(_:_:)) |
| 实际运行 Fontconfig 2.15 的 fc-query 并与 fontTools 读数交叉检查 | 单文件名称与系统工具输出相符；本工具增加跨文件槽位冲突，系统实际的字体匹配策略仍由排版平台决定。[原始结果](evidence/v0.txt) · [Fontconfig](https://www.freedesktop.org/wiki/Software/fontconfig/) |

范围为静态 OpenType 命名及样式链接；遇到可变字体记录默认字面并在 JSON 标示 variable，命名实例、轮廓、字体渲染与安装行为需另行验证。每条可比较的 ID 1 都按平台、语言、规范等价名称（NFC）及四式槽核对。当前匹配平台 0、1、3 的标准语言编号；大于等于 0x8000 的文件内语言标签索引只在原始记录列出。跨平台本地化别名、实际系统回退顺序，仍需在目标排版系统核对。单文件名只作定位，未用文件名推断字重。输入是本地发行包，不触碰操作系统字体设置。

## 立项与证据

批次 20261201-68f0cdf3，项目 P05，负责人为该批独立项目代理 P05。目录 font-rollcall--68f0cdf3--p05。最需确认的两个问题是多记录、多字面解析能否核对到实际系统读数，以及跨表位与文字名称是否被错误混用。验收覆盖未改动发行字体、冲突文件、错误输入、集合、扩展家族、可读与 JSON 报告及可重复的退出码。项目专注安装命名与四式槽位，与字形覆盖、BDF 裁切和排版渲染任务的输入判断不同。[迭代及验证](evidence/STAGES.md)

随附 Noto Sans Thai 两个原始 TTF 来自 Debian fonts-noto-core 20201225-2，许可 SIL Open Font License 1.1。保留发行版权与完整许可，并附文件 SHA-256。项目实现、演示和测试为此次原创；使用 Python、fontTools、Fontconfig 和 unittest。[字体版权及许可](samples/Noto-LICENSE.txt) · [Noto 源码](https://github.com/notofonts/noto-fonts) · [校验值](evidence/v0.txt)
