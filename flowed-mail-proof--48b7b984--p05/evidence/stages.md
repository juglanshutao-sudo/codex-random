# 版本与试验

## V0   原始字节

目标与失败条件见 [V0](V0.md)。独立字节探针读真实附件，保存[原始 stdout](v0.txt)。确定 L7、L8 在 format=flowed 与 fixed 两种解释下的差异。尚无用户导出工作流。

## V1   可重读的校样

实现 MIME 选择/解码、段恢复、输出、源行表与失败报告。运行 `python -m unittest -v`（[原始结果](v1-tests.txt)），10 项用例包含 8、24、72 栏宽往返、quoted-printable、base64、固定布局、三类软行异常、错误字符集与非法输入。以 `python tools/case_result.py newline.eml` 产生[无正文的原件结果](real-case.jsonl)。`python flowed.py proof examples/handover.eml demo/width24 --width 24` 生成随附工作示例。可重复读取原文、深度、签名与段类别。未解决精细 Unicode 字素宽度、邮件签名验证与多部件整信重建；后两者不在本工具范围。

独立评审待冻结 V1 后进行。

## V2   导入时分清传输填充和段落软断

依据独立评审 F1–F3，先按结构化 CTE 头取机制及语法错误，再在 quoted-printable 传输层删除行尾填充、解码 =20 和软断。输出前分别检查阅读稿和带标记的 MIME 行宽。重跑独立初审脚本及十组原有测试。真实附件在两种栏宽均保持原来的 10 单元，填充示例现在保留两行，合法注释成功解码，9 格引文在 8 栏下发出提示。见 [V2 实测](v2-transfer.txt)。修正由批次主写者实施，独立复验另记。

## V3   保护传输中的有效尾空格

原 ASCII 出口采用裸 7bit，格式化段落及签名靠行尾空格表达。V3 对这类输出启用 quoted-printable 保护，仍保留短纯 ASCII 正文的 7bit 表示及长行、非 ASCII 的 base64 路径。使用标准库独立 MIME 解码器回读，并对每一传输行注入空白后复读，逐单元相同。真实邮件在两种栏宽的校样重开、宽度告警、嵌套引文也重跑通过。[12 项测试](v3-tests.txt) · [真实邮件和边界记录](v3-roundtrip.txt)
