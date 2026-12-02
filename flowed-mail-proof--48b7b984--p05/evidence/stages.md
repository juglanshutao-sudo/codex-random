# 版本与试验

## V0   原始字节

目标与失败条件见 [V0](V0.md)。独立字节探针读真实附件，保存[原始 stdout](v0.txt)。确定 L7、L8 在 format=flowed 与 fixed 两种解释下的差异。尚无用户导出工作流。

## V1   可重读的校样

实现 MIME 选择/解码、段恢复、输出、源行表与失败报告。运行 `python -m unittest -v`（[原始结果](v1-tests.txt)），10 项用例包含 8、24、72 栏宽往返、quoted-printable、base64、固定布局、三类软行异常、错误字符集与非法输入。以 `python tools/case_result.py newline.eml` 产生[无正文的原件结果](real-case.jsonl)。`python flowed.py proof examples/handover.eml demo/width24 --width 24` 生成随附工作示例。可重复读取原文、深度、签名与段类别。未解决精细 Unicode 字素宽度、邮件签名验证与多部件整信重建；后两者不在本工具范围。

独立评审待冻结 V1 后进行。
