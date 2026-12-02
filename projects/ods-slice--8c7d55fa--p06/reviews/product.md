# P06 有址表窗独立产品评审

**裁决：通过。** 任务 `20261201-8c7d55fa-P06`，版本 `1.0.0-rc1`，冻结提交 `7d12f64f1f3e9fc803f3b6293674a8f21badf4dd`。独立审查者 `/root/research_question`，2026-12-02 UTC。审查前以 `git ls-tree -r` 确定冻结文件列表，重算该项目 13 个文件的 Git blob ID，全部与冻结树一致。命令在 `/tmp/cedar-question-9apbMn/projects` 下相应项目的临时副本运行，工作环境为 Linux 6.18.64 x86_64、CPython 3.12.14。

## 导入核对

在副本运行 `python -B -m unittest discover -s tests -v`，11 项通过，包括把 1,048,576×16,384 个逻辑位置以重复行列编码后只提取右下四格，以及与独立展开的小表核对。对真实 Calc 文件执行如下命令。

```sh
python -B ods_slice.py sheets examples/dispatch.ods
python -B ods_slice.py slice examples/dispatch.ods --sheet Shipments --range B1:F4
python -B ods_slice.py slice examples/dispatch.ods --sheet Shipments --range B1:F4 --format jsonl
soffice -env:UserInstallation=file:///tmp/cedar-question-9apbMn/calc-profile --headless --convert-to ods --outdir /tmp/cedar-question-9apbMn/calc-out examples/dispatch.fods
python -B ods_slice.py slice /tmp/cedar-question-9apbMn/calc-out/dispatch.ods --sheet Shipments --range B1:F4 --format jsonl
```

工作表名为 Shipments、Dispatch notes。B1、C1 标为由 A1 覆盖；D1、E1 是实际空格，F1 缺节点。D3 为公式，原词法数值为 36，缓存标为 present；E3 的布尔值为 false。使用 LibreOfficeDev 26.8.0.0.alpha0 从可读 FODS 重新生成 ODS，两份工作簿的 20 行 JSONL 与 evidence/dispatch.jsonl 逐字节相同。输入 ODS 的 SHA-256 在读前读后均为 4577e3122ba4c36fbbd17e71a308d96069dd3f15827581616eeb17320f1f1558。

## 失败路径、实现与范围

保持 jsonl 输出，依次指定不存在的表 unknown、反向 F4:B1 和过大选区 A1:Z9999，均返回 2，标准输出均为空；标准错误分别列出可用表名、指出方向、提示 50,000 个地址上限。阅读 Window.parse、SheetWindow.read_row、stored_cell、load_window 和输出路径，确认合并源可以从选区上方/左方传入、覆盖格保留自身值，重复跨度先与矩形求交。测试另验证不完整 XML、缺失公式缓存、前导零表达的字符串与显示文字。

作者附有 FODS 来源、Calc 导出工作簿和独立生成的压力样本。公开的 Docling 问题确有报告者测得 96.9 秒的历史案例。本次核对只涉及此工具的局部抽取，测试没有比较当前 Docling 性能。没有重新计算公式、复现样式或测试真实企业账本，缓存应按文件中所存内容理解。[原始问题](https://github.com/docling-project/docling/issues/4659) · [OASIS OpenDocument 1.3](https://docs.oasis-open.org/office/OpenDocument/v1.3/os/part3-schema/OpenDocument-v1.3-os-part3-schema.html)

