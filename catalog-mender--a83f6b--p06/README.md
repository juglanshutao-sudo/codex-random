# Catalog Mender

翻译维护者收到新版 gettext 模板后，用 `refresh` 生成可编辑的 PO，用 `audit` 找到仍需复核的消息和具体复数槽位。两个源文件均保留。Python 3.10 或以上，核心 CLI 无第三方依赖。

## 从示例开始

在本目录运行以下命令。示例是一个更新了界面文案的波兰语项目。

```bash
python3 catalog_mender.py refresh examples/messages.pot examples/pl.po -o /tmp/pl-next.po
python3 catalog_mender.py audit /tmp/pl-next.po
python3 catalog_mender.py audit /tmp/pl-next.po --json
python3 -B -m unittest discover -s tests -v
```

第一条命令应报告 4 个匹配、2 个新条目、2 个新归档。第二条会列出 4 个待办。翻译员可以从源文件位置找到界面，并在新 PO 中编辑下列内容。

| 消息 | 本次发现 | 如何处理 |
|---|---|---|
| Shelf / Shelves | 三个复数槽中的第 1 号为空 | 核对语境并补全 `msgstr[1]` |
| Archive | 已有译文带 `fuzzy` 标记 | 阅读前一个源字符串，确认译文后移除标记 |
| One result / All results | 原复数文本变更，三个新槽均为空 | 参照文件末尾归档的旧译文，翻译当前消息 |
| Preferences | 新的单数消息 | 在 `msgstr` 中填写译文 |

编辑完成后再次执行 `audit`。两条 `Open` 分属不同上下文，均已匹配；旧的 `Mute alert` 仍在归档区。可直接打开 [刷新后的完整 PO](examples/refreshed.po) 和 [该 PO 的审查清单](examples/review.json) 对照。

## 命令与返回值

`refresh TEMPLATE LOCALE -o OUTPUT` 读取模板里活跃条目的顺序、源注释和位置。仅当 `msgctxt`、`msgid`、`msgid_plural` 全部一致时，携带旧译文、译者注释、前一源文和 fuzzy 状态。活跃消息身份在同域内必须唯一。新增项依据目标语言的 `nplurals` 建空槽。移出模板的旧项归档为 `#~`。原本已归档的条目保持归档。写入前完成解析，在目标同目录创建临时文件并原子替换；目标不能与任一输入指向同一文件。

`audit LOCALE [--json]` 从 PO 计算当前工作量。清单按活跃条目顺序列出上下文、源字符串、PO 行号、源位置、缺失槽与额外槽。新消息写入 PO 后，与此前一直未翻译的消息拥有相同的 gettext 表示，二者都列为 `untranslated`。归档不参与活跃合计。结构就绪表示已填满且未待确认，译文是否自然仍由译者判断。

| 退出码 | 场景 |
|---|---|
| 0 | 刷新成功，或审查没有待办 |
| 1 | 审查发现可处理的待办；JSON 仍可读取 |
| 2 | 语法、元数据、参数或 I/O 错误，诊断写到标准错误 |

## 输入边界

处理单域、UTF-8 文本 PO/POT。支持普通/空上下文、单双数、稀疏索引、常见 C 转义、多行字符串、注释、位置、前一消息和归档条目。输出重新排版，保留字符串值。模板头允许占位 charset，生成文件保留目标 PO 的头部信息。复数语言必须声明 1–64 个槽。本工具读取 `nplurals`，未执行 `plural=` 公式。合法的空白译文与 gettext 的非空字符串语义一致。多域指令、数值转义和不能识别的语法会报告错误。发布流程仍应运行项目的编译器以验证格式串和运行时选择。

## 需求与取舍

- Google 的 mdBook 翻译流程要求更新 POT、合并后逐条复核 fuzzy。它给出手工操作顺序，本项目把具体待办和退出码交给维护脚本。[mdBook i18n 使用说明](https://github.com/google/mdbook-i18n-helpers/blob/main/i18n-helpers/USAGE.md)
- Django 文档展示相同文本在不同上下文可使用不同译文，并说明默认编译会跳过 fuzzy。这里将二者作为实际发布风险，用独立上下文测试和审查项覆盖。[Django 翻译文档](https://docs.djangoproject.com/en/5.2/topics/i18n/translation/)
- GNU msgmerge 是成熟的合并工具，支持模糊匹配开关、保留前一消息等。本项目选择完整身份相等这一条迁移规则，将模板改写前的人工文本留在归档，并产出机器可读的待办。需要广泛格式、编译和语言级校验时，应使用 GNU 工具链。[GNU msgmerge](https://www.gnu.org/software/gettext/manual/html_node/msgmerge-Invocation.html)
- GNU 描述了目标语言可能需要多个编号译文。示例采用三槽，分别验证中间有缺口和超出范围的人工译文依然可见。[GNU 复数规则](https://www.gnu.org/software/gettext/manual/html_node/Plural-forms.html)

上述资料证明现有维护流程和复核职责；本项目尚未收集外部用户使用数据。

## 版本与验收记录

本地记录日期为 2026-12-01 UTC，批次为 20261202-a83f6b。V0 首先通过 [键迁移用例](tests/test_reconcile.py) 检验跨上下文误用和复数源文变更。运行记录见 [V0](evidence/v0.txt)。V1 加入文本读写、完整命令、对应示例、退出码和原子写入。验收命令及原始计数见 [V1](evidence/v1.txt)。额外试验使用本机 TeX Live 提供的真实 POT 和波兰语 PO。其 401 个活跃条目的第二次刷新与第一次逐字节相同，77 个已归档条目仍可见。该样本没有活跃复数消息，所以另有显式三槽测试。

源代码、中文说明、测试和小型 Counter 示例为本批次原创。真实 TeX Live 输入文件保留在操作系统安装目录，仓库只附路径、指纹与计数。链接文档归原作者；未复制外部目录和译文。本项目未另附开源授权。

## 跨版本的归档与恢复

运行以下命令可查到样例里保留的波兰语旧译文，包括旧的复数源词、三个译文槽、原始上下文、备注和标记。输出亦见 [归档样例](examples/history.json)。

~~~bash
python3 catalog_mender.py history examples/refreshed.po --msgid 'One result'
python3 catalog_mender.py history examples/refreshed.po --json
~~~

模板再次出现相同消息时，默认刷新会产生空译文。若希望译者看到以前的候选，可添加如下开关。它只在恢复的项目没有活跃的精确匹配时查询历史；上下文、单数源词、复数源词必须全部相同。只有一份带译文的历史记录且所有预期槽完整时，才带回候选及原译者备注，自动标记 fuzzy。多个带译文的版本即使文字相同也交由译者从历史中核对。已有活跃译文和全部旧记录均保留。确认并清除 fuzzy 后，默认的 GNU 编译才能把这条候选交给应用。

~~~bash
python3 catalog_mender.py refresh examples/return.pot examples/refreshed.po --suggest-archived -o /tmp/pl-suggestions.po
python3 catalog_mender.py audit /tmp/pl-suggestions.po
~~~

返回模板将 All results 改回 Many results。此例应报告一条历史候选；找回的三个旧槽都有值，但仍带有 fuzzy 标记，审查时会明确列出。

标准 PO 格式使用上下文及单数源词识别条目。若归档记录与活跃记录或另一份归档冲突，磁盘上将重复的归档放在独有的 `catalog-mender.archive/v1/…` 上下文中。紧邻的译者注释 `# Catalog Mender archived msgctxt v1: …` 记录原上下文，使用 JSON 区分空字符串和无上下文。程序重新打开时取回原值。这个上下文前缀与配套注释的组合由本工具保留；编辑时请一并保留二者。非冲突历史使用常规的 `#~` 归档。调用 `history` 可直接使用逻辑身份检索。若后续工具删除归档，历史也会随之删除。

## GNU 兼容性复核

V1 自测覆盖了自有文本读写，但独立人员实际运行 GNU msgfmt 后发现示例无法编译。V2 修正了前一源文与标记的顺序，以及活跃项和归档项之间的重复身份。独立人员原先的三个故障用例均已在 V1 上复现，并在修正后编译成功。日志见 [V2 复现记录](evidence/v2.txt)。V3 增加只读历史检索和可选的恢复候选，从而能处理改词、撤回、恢复、译者确认后再次撤回，以及同源多译的交接。数据集模拟西班牙语物料界面，包含两种复数源词、两次人工确认和三个历史版本。

~~~bash
# 安装了 GNU gettext 时，运行全部断言并从编译的 MO 读回译文。
python3 -B -m unittest discover -s tests -v
msgfmt -o /tmp/catalog-mender-demo.mo examples/refreshed.po
python3 -c 'import gettext; t=gettext.GNUTranslations(open("/tmp/catalog-mender-demo.mo","rb")); print(t.pgettext("action","Open"))'
~~~

集成测试会从 PATH 找到 msgfmt，也接受环境变量 MSGFMT 指定的可执行文件。未安装时四个 GNU 专用用例会明确跳过，跨版本测试仍校验文本语义。当前测试使用 GNU gettext-tools 0.23.1。测试验证 fuzzy 候选在运行时仍返回源词、人工确认后恢复正确的上下文复数、歧义时保持空槽，并在整个版本链上编译各次交付。完整执行命令和结果见 [V3 原始记录](evidence/v3.txt)。GNU 工具位于本次实验临时目录，未随项目分发。
