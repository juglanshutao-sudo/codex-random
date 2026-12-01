# 版本记录 · 2026-12-01 UTC

## V1 基线

独立评审在提交 `fca10fdc1bc149007c1e971430f53ad2fe655aca` 上通过 15 点温度回归，并在外部再分析场上与 SciPy 全场解码、netCDF-C 首尾原码作了对照。评审者复现了 NC_BYTE 的合法偏宽范围被拒绝及错误路径句柄告警。[独立评审及命令](reviews/independent-v1.md)

## V2 · 修复 byte 解释域

在原始版本重复运行评审给出的二进制样例：有符号原码 [0,127,-56,-1]、`_Unsigned=true` 和 int16 范围 [0,250]，命令以状态 2 返回，未产生报告；另一条出界选点命令伴随 mmap 关闭告警。[本地复现](../evidence/v2-before.txt)

对 NC_BYTE 的 `valid_range`、`valid_min`、`valid_max` 分别处理同宽位模式及较宽的有符号整型端点。显式 `_Unsigned` 优先，没有显式声明时采用 Appendix A 的较宽端点意图。有效解释域为 0..255 或 -128..127。例中四个原码解释为 [0,127,200,255]，前三个有效，最后一个标作 above。同宽 int8(-6) 上限等价于无符号 250。对于声明有符号但传入 250、无符号却传入 -1 或 256 等矛盾元数据，继续报错并且不生成报告。[规范附录 A](https://docs.unidata.ucar.edu/netcdf-c/current/attribute_conventions.html)

扫描异常现在先释放异常堆栈持有的 NumPy 文件视图，再结束内存映射，出界选点仅输出一条定位诊断。在 Python 3.12.14 / SciPy 1.17.0 下实测 6 个成功的属性组合、4 个域外属性组合、1 次选点失败。[V2 验收](../evidence/v2-after.txt)

## V3 · 从报告返回源文件

V1 导出包含 SHA 和下标，接收者仍需编写代码判断当前报告是否误改。外部评审用独立的 netCDF-C 函数手工检了两个样点，成为产品化参照。V3 将该方法做成只读 `verify` 子命令，并在报告中记录原取样计划。SciPy 原码读取路径复算全部统计和每个导出字段，netCDF-C 按索引再次读取每个导出原码。全场回放复用了项目自己的 CF 规则，独立读库核对的是存储码；另一解码器的物理值对照仍由原温度回归负责。

| 可复现比较 | V1 | V3 实测 |
|---|---|---|
| 同事收到温度报告和原文件 | 手动按下标取值 | 单命令核对 15 个格点与 3 条独立原码，源文件改名亦可 |
| 表格某一列被覆盖 | 留给使用者检查 | 分别改写 stored、packed、index、坐标、单位、status、selection 和 physical，8 种均返回 2，指出行和字段 |
| 汇总计数或原文件变动 | 可人工比对来源哈希 | 计数被改可定位到 counts；源文件增加字节会在重算前被拒绝 |
| 删除样点，或整份换成同源的另一种合法取样 | 取样参数未留存 | 删除行触发计数/回放错误；整体替换可用独立保存的 report_id 识别 |
| 历史报告 | 由原工具生成 | 回放 V1 的统计及现存样点，明确显示“legacy rows only” |
| 再分析 air 变量 | 独立评审抽取首尾两个原码 | 新增中间时空位置；完整重算 3,869,000 个格点，以另一分块大小独立取 3 原码，并核对报告编号 |

再分析源文件 SHA-256 为 `c606b89c35970a2983b914b76df4adbb409003ef34aa7cfd7f582e41f307482b`，长度 7,751,328 字节。复核使用 netCDF-C 4.9.3。重建报告的命令如下。外部源数据不随测试下载，替代的离线受控样本随项目附带。

```sh
python cf_lens.py audit air_temperature.nc air --point 0,0,0 --point 2919,24,52 \
  --point 1459,12,26 --chunk-size 9941 --out air-report
python cf_lens.py verify air_temperature.nc air-report --chunk-size 32771 \
  --expected-id 8f7e0edab07efa412cb5e6c4bbb3e234539bf251f50fb228fe6a7407a5f71f07
```

[真实场报告](../evidence/v3-air-report/summary.json) · [真实场复核回读](../evidence/v3-air-verification.json) · [篡改与兼容性回归](../evidence/v3-provenance-tests.txt)

取样计划重放从 schema 2 起可用。报告编号基于两个原始导出文件的字节，重新排版或转换换行会改变编号。接收者应从单独保存的记录取得编号。V3 保持 CDF-1/2 输入范围，未来格式可另行实现。
