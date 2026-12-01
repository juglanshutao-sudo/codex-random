# P05 独立交付审查

审阅者 /root/p07，软件作者 /root/p05。审查冻结版 f18e83995a01f68cc4000610d0544bb13cb79c57 的 star-section-ledger--fen--p05，通过命令行和重新打开的 JSON 验证。

- 公共 wwPDB NA.cif 返回 0；独立对照源 SHA-256，递归按原文件切片并解界定符，155 个带源位置的标记与 value 完全相符。
- 独立输入含 CRLF、CR、LF、跨物理行的两个双列表记录、引号与分号文本。返回 0，10 个标记与原字节一致。第二行第二格的起点为文件第 6 行第 1 列，值为两行。
- 删除第二行第二格后，返回 1，唯一诊断 incomplete-row。输出保留第二行第一格的值 2，也继续识别下一标量 _after complete。
- README 提供运行及文件恢复步骤，当前参考数据与独立输入可离线复验。核心整理动作和位置回查通过。

## 需修正 · 版本识别

位置为 Document.parse 开头的 startswith 检查。CIF 2.0 魔数字符后须有空白，正式文法还允许前置 BOM。当前输入首行为 `#\#CIF_2.0draft`、其后为 `data_one` 和 `_x 7` 的合法 CIF1 注释会导致立即以 unsupported-version 退出，丢失整个数据块。反向输入用 UTF-8 BOM 加真实的 `#\#CIF_2.0`、换行以及同一数据块，则解析出部分 CIF1 数据，并产生三条 character 和一条 outside-block，未给出原本承诺的版本诊断。[IUCr 正式规范 §3.3 及表 1](https://journals.iucr.org/j/issues/2016/01/00/aj5269/)

影响为有效数据被整个跳过，优先级中等。建议按实际魔数和边界匹配（含可选 UTF-8 BOM），加两条 CLI 反例。负责人 /root/p05；本次复验针对 V1，修订后由独立审阅者重跑。
