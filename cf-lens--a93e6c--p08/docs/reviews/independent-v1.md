# P08 · CF Lens 独立工程评审

任务 20261201-a93e6c-P08，评审人 /root/review_tools，2026-12-01 UTC。用 git archive fca10fdc1bc149007c1e971430f53ad2fe655aca:cf-lens--a93e6c--p08 解到独立目录。Linux x86_64、Python 3.12.14、SciPy 1.17.0、NumPy 2.3.5、系统 libnetcdf.so.22。检视 cf_lens.py、README、docs/charter.md、data/README、tests/pilot.py 与 tests/verify.py。

**判断**　真实再分析气温的原码、先判定后换算、全场统计、来源指纹及精确样点交接成立。对 classic byte 合法宽整型界限的支持存在缺口。

- **现有参照。** 样本 example_2.nc 与独立安装的 SciPy 发行版同 SHA。执行 list / audit，将 CSV/JSON 重新打开，全部 15 点与 SciPy maskandscale 比对，14 有效、1 填充，无效点物理值为空，14 个有效值最大绝对差 0。项目四个原测试及 pilot 通过。CF 的原码先判定原则、Unidata 隐式界限和 SciPy 精确掩码样例共同覆盖日常解释；项目按原因导出索引和文件指纹，额外提供通用解码器缺少的核账信息。[CF](https://cfconventions.org/Data/cf-conventions/cf-conventions-1.11/cf-conventions.html) · [SciPy](https://github.com/scipy/scipy/blob/v1.17.0/scipy/io/tests/test_netcdf.py)
- **新增真实数据。** 从 xarray-data 下载 NMC 4 次/日近地面再分析 air_temperature.nc（7,751,328 字节，SHA-256 c606b89c35970a2983b914b76df4adbb409003ef34aa7cfd7f582e41f307482b）。审核 air，chunk-size=9941，点名 [0,0,0]、[2919,24,52]。重开汇总与 CSV，3869000 点均有效，范围约 221.0–317.4 K，与独立 SciPy 解码全场计数、极值一致；调用不同实现的 netCDF-C nc_get_var1_short 取出首/尾原码 24120、29569，乘 0.01 得 241.20 与 295.69 K，文件维序、坐标、单位和源 SHA 可从 CSV 回查。该样本是实际再分析产品，区别于随项目发行的两个回归夹具。[数据](https://raw.githubusercontent.com/pydata/xarray-data/master/air_temperature.nc)
- **错误输入与保全。** 15 点数据请求下标 15 返回 2，不生成目录。输出目录已经存在时返回 2，重开原 JSON/CSV 内容保持一致。点越界时 SciPy 额外打印 mmap 无法关闭警告；属低严重度的失败路径诊断噪音。
- **中等兼容问题。** 构造 NC_BYTE 变量 v，维长 4，_Unsigned="true"，valid_range=np.array([0,250],dtype='i2')，未设置缩放，存入 [0,127,-56,-1]。按位解释为 [0,127,200,255]，预计前三项有效，末项 above。实际 audit 返回 2，报 valid_range cannot be represented in stored int8。Rule.codes 先强制用有符号存储域检查所有属性，无法表示已按意图声明的 250。Unidata Appendix A 对 byte 的 valid_min/max/range 明确允许有符号整型属性表达预期范围。修复应兼顾 same-width 位模式和较宽界限，并继续拒收超出解释域的值。[Unidata Appendix A](https://docs.unidata.ucar.edu/netcdf-c/current/attribute_conventions.html)

原始输出保存上游真实数据指纹、命令、两种独立解码的数值和宽界限反例。全场检验关注此单变量，未验证 NetCDF-4 或全文件合规性。
