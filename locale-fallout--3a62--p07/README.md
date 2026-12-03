# 翻译退潮线 · Locale Fallout

发行维护者可以把上一个版本和候选版本的源码树交给同一条命令，按语言查看哪些翻译在打包后会丢失。默认 CI 只拦截能够追溯到上一版可用译文的损失。已有欠账、新增文案、找不到前身的改写，各自有单独的计数。

## 直接运行

在本目录运行，需 Python 3.10+。PO 解析器随附，核心命令可离线运行。

```sh
python fallout.py demo/old demo/new --gate report
python fallout.py demo/hello/2.10 demo/hello/2.12.1 --gate report
python fallout.py demo/old demo/new --format json > report.json
```

第三条命令生成完整报告，示例退出码为 1。用 `--gate report` 可在保存相同报告时返回 0。以快照为输入，每个域有一个独立目录，目录包含 `<domain>.pot`、`fr.po`、`de.po` 等同级文件，程序会从根目录递归发现域。域由 POT 文件名确定，语言由 PO 文件名确定。两个快照允许增加或移除语言。若删除整个域，旧键列入 JSON 的 `removed_template_keys`。同名域或游离的 PO 将报告文件位置。

## 如何解读

自编示例中法语原有按钮 `button/Retry` 可译为“Réessayer”。候选版把按钮改为 `Try again`，PO 保留了旧键及模糊译文。默认编译时按钮回退为英文，程序报出一项 `regression`。德语同一个按钮在上一版已经模糊，两版都回退，所以记一项 `debt`。菜单中也有 `Retry`，其上下文不同，翻译仍可用。

|结果|每个当前翻译槽的计数含义|
|---|---|
|regression|旧译文可用，当前回退或出现空输出|
|debt|已有可比旧槽，两版均无可用输出|
|unlinked_gap|当前无译文，无法可靠配对|
|restored|旧槽不可用，当前已译|
|retained|两个可比槽均可用|
|unlinked_ready|当前有译文，缺少可比旧槽|

每个单数计一槽。复数根据语言头中的 `nplurals` 分槽，不按英语单复数预设两槽。JSON 给出域、语言、上下文、当前/旧键、槽号、两端 PO 位置、模板位置和原因。文件行号指向词条开头，可能落在注释上。旧键按当前域和上下文精确匹配，其次使用当前 POT 与该语言 PO 的显式 `#|` 历史线索。缺失、矛盾、多人共享的前身均保留线索供审阅。不同语言的历史注释可能不同。无历史线索的改写与新增文案一并列入未配对项。JSON 中移除键按模板字面差集列出，可能也是改名的原键。

GNU Hello 随附法语样本来自两个公开发行包，2.10 和 2.12.1 的编译后回退分别为 3 和 30 槽。4 个新回退由明确旧键追溯到过去的可用译文，其他 26 项缺少对应前身；2 个已关联槽恢复，14 个保留。增加的回退总数不能直接归因于现存翻译退步。样本仅覆盖这两个版本的法语目录。[来源与授权](REFERENCES.md)

## 当复数原文变化、旧译文仍能显示

```sh
python fallout.py demo/plural/base demo/plural/stale --gate report
python fallout.py demo/plural/base demo/plural/fuzzy --gate report
python fallout.py demo/plural/base demo/plural/duplicate --format json
```

这组例子把模板中的 `file / files` 改为 `file / directories`。两个翻译槽的报告取决于发行包实际携带的 PO。

|候选目录|编译后以 n=2 查询|报告|默认退出码|
|---|---|---|---|
|stale：PO 仍声明 files|fichiers|2 retained，另标记 2 stale_compiled|0|
|fuzzy：PO 已跟随模板改名，旧译文待复核|directories|2 regression，原因 fuzzy，模板复数已变|1|
|fixed：PO 与模板一致、译文已确认|répertoires|2 retained，0 stale_compiled|0|
|duplicate：重复定义 msgstr[1]|GNU msgfmt 拒绝该目录|stderr 指向 fr.po 第 11 行，指出期望与实际编号|2|

`stale_compiled` 是附加标记，统计“属于过期词条且仍能取到非空译文”的槽。判断依据是当前 PO 与 POT 的复数源文不一致；两个槽属于同一词条，因此计作两槽。词义是否正确仍需人工判断。用 `--gate regression-or-stale` 可以在 CI 中同时拦截已证实的可用性退步及这类待复核的旧译文。

JSON 中 `sources.old_pot/old_po/new_pot/new_po` 各自保存词条文件、起始行、上下文、单数原文、复数原文以及该文件声明的 `#|` 旧标识。未找到相应词条时为 null。`alignment` 说明两版各自的 PO 与 POT 是否对齐，`template_plural_changed` 指明已配对模板之间的复数变化（缺前身时为 null）。实际查询结果见 [GNU MO 对照](evidence/plural-oracle.json)，单条账目格式见 [完整 JSON](evidence/plural-stale.json)。

## CI 与故障排查

|选项或状态|行为|
|---|---|
|默认 `--gate regression`|存在已证实新增损失时返回 1|
|`--gate all-gaps`|当前任何槽有回退或空输出时返回 1|
|`--gate report`|有效输入返回 0，保留全部明细|
|`--gate regression-or-stale`|可用性退步或过期复数词条仍输出译文时返回 1|
|无有效输入、重复或跳号的复数槽、重复键、目录不明确、语法或复数槽不合要求|stderr 报出原因并返回 2|

例如 `python fallout.py demo/old demo/typo` 会指出第二棵树找不到模板并退出 2。修正输入路径后重跑。将 JSON 与构建日志一起留存，再按 `new_po.file` 与 `new_po.line` 找译文，在缺少 PO 时看 `pot`。可用 `python -B -m unittest -v` 重放 15 项自动化用例。GNU msgfmt 在 PATH 中时，`python -B evidence/plural_oracle.py` 和 `python -B evidence/runtime_oracle.py` 会在临时目录编译只读输入副本，核对哈希以及实际 MO 结果。

## 可解释范围

采用默认 GNU msgfmt 策略，排除 fuzzy 和 obsolete 词条。已确认且等于源文的非空译文算作可用。首复数槽为空会导致整条不进入 MO；首槽有值而后续槽为空会产生空串。后者在 `new` 中明确标为 `blank_output`。这些路径已用 GNU msgfmt 和 Python GNUTranslations 实测。提供程序自身选择多语言回退链、打包时传入 `--use-fuzzy`、实际页面调用频率等信息需要另行测量。Debian 安装器对整块模板的英语回退属于应用层行为。

支持通常的分行 PO 文本及其声明编码，复数范围为 1 至 10 槽。复数规则语法使用 Python gettext 接受的表达式；字面表达式变化会保守地取消槽级归因。每个域在两版合计至少需要一个 PO；新语言缺少任何旧目录时单列未配对。工具以源目录内当前 POT 作为应用查询清单，不能证明每个词条都在界面上触发，也不能检查翻译措辞质量。对于语言别名、域重命名或工程安装布局，请先将参与比较的目录整理为上述结构。

[迭代与复现](ITERATIONS.md) · [真实样本结果](evidence/hello-fr.txt) · [自编样本结果](evidence/demo-matrix.txt)

[发布版本的独立验收与复验命令](ACCEPTANCE.md)
