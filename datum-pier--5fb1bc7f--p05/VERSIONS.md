# 开发与复现记录

## V0 · 机制验证

按冻结的 [验收假设](evidence/v0-plan.md)，先以毫米整数手算标石差、出版表差、往返及人为 20 毫米错抄。两枚标石推出 1594 与 1595 毫米，扰动后残差 −21 毫米。可独立运行 python3 -B evidence/v0.py，比对 [原始结果](evidence/v0-run.txt)。遗留工作是使站期和单位匹配、输出归档及重开经过真实文件入口。

## V1 · 可审基线

完成原始 HTML、MDAPI 基准表读取，标石 CSV 行级核对、多个观测的有向转换、保守舍入界及自包含 JSON 报告。测试使用 V0 的整数结论复核十进制实现，穷举两张示例表的全部可选基准对并逐对回算。

| 运行命令 | 检查结果 |
| --- | --- |
| python3 -B pier.py audit examples/observed.json --save evidence/observed-report.json | [11 石核对，真实水位 0.518 → −1.077 米](evidence/v1-observed.txt) |
| python3 -B pier.py reopen evidence/observed-report.json | [从内嵌材料重算](evidence/v1-reopen.txt) |
| python3 -B pier.py audit examples/mdapi.json | [站点零面路径，11 石相容](evidence/v1-mdapi.txt) |
| python3 -B pier.py audit examples/scope-errors.json | [三条带原因的拒绝](evidence/v1-refused.txt)，退出 2 |
| python3 -B -m unittest discover -s tests -v | [10 组检查](evidence/v1-tests.txt)，含临界舍入、伪造站号、未列 NAVD88、负数、损坏归档、同名导出保护及 CLI 退出码 |

运行系统为 Linux，Python 3.12.14。可用 sha256sum -c evidence/sources.sha256 验证本包四个来源文件。报告保存命令仅新建文件；复现时可以自行指定新的临时文件名。仍待独立评审，其他站的表头变体和尚无直接标石依据的基准对是进一步验证的范围。
