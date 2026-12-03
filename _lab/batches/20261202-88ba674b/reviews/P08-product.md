# P08 浮标等压剖面对照 · 独立产品评审

批次 20261202-88ba674b，create_batch。评审 /root/review_tools，回报 /root，未参与实现。初审提交 `d9085e2c006486477aca52384ee46ce257df1111`。按文件核对冻结提交的 blob，再在临时副本操作。

```sh
python isobars.py compare samples/D6902766_001.nc samples/D6902766_002.nc --levels 1 10 100 500 2000 > comparison.json
python isobars.py table comparison.json > comparison.tsv
```

两组 N_PROF 配对、两参数、五个压力面，另用 csv/text 重开 TSV，共 20 行。共 14 个单侧非空值，以独立 SciPy NetCDF 读实例从源文件取其模式、原层压力、温盐值、两项 QC；用两端压差作权重平均重算，全部在 1e−10 内。主剖面 100 dbar 的两期温度均据层 95、96，分别为 23.8176000122 与 24.0164550441 °C，后减前 0.1988550319 °C。把两个 NC 次序交换退出 2，提示核查相邻周期、方向和取样。检查了公开数据署名及样本、按 DATA_MODE 选择读列、配对、断点状态和 JSON→TSV 交付入口。

**重要发现：同压同值的可用相邻括点会被错误排除。** 复制第一期 NC，用 scipy.io.netcdf_file 的 a 模式把主剖面 PRES_ADJUSTED、TEMP_ADJUSTED 全部置各自的 _FillValue，然后把前四层分别设为压力 [99, 缺测, 99, 101] dbar、温度 [20,20,20,24] °C，PRES_ADJUSTED_QC、TEMP_ADJUSTED_QC 的这四项均置字符 1。执行 `python isobars.py compare duplicate.nc duplicate.nc --levels 100 --params TEMP --profiles 0 0`。层 2、3 相邻且 QC 合格，跨度仅 2 dbar，结果应为 22 °C、自差 0。初版返回 missing_pressure_between，标阻断层 [1]，delta=null，两个 99 dbar 原行 0 和 2 又都在 nodes 里。Series.sample 只选每个同压组的第一个合格行，使层 0 抢占有效层 2 的角色。

复验要求在组内所有同压同值的合格行里找不跨缺口的一对，并能指出实际取的两个层号；若所有组合都跨缺测仍须 null，若同压有效值互相冲突须继续提示 pressure_conflict。独立覆盖限于两期公开实档和临时修改的主剖面，无额外海区或 BGC 文件。

**初审判定：需修同压括点后复验。**

## 修订复验

复验提交 `363878f895e70eb5d4eecab67c9de5123063f874`，逐项比对源码与样本的 Git blob 后，在临时副本设 PYTHONDONTWRITEBYTECODE=1 操作。用原四层 NC 按同一命令自对照，双方结果均为 linear，所选原层 [2,3]，得到 22.0 °C，delta=0。把两条 99 dbar 都放在缺测之前（99、99、缺测、101），返回 missing_pressure_between 与空差值；恢复原压力再把第一层温度改为 21，则同压的两个合格温度互异，返回 pressure_conflict 与空差值。

用原两期公开 NC 各运行一次 --max-gap 20 和 5，再运行 `python -B policy_diff.py gap20.json gap5.json`。将表的每行重新与两份 JSON 的剖面对、原参数、浮点压力及四项状态逐一比对。共 20 行，16 行 unchanged，主剖面 500 dbar 的温度及盐度均 withheld，另 2 行 reason_changed。仅替换第二报告第一份文件摘要、或将第二报告改为仅含 100 dbar 的实际新报告，分别退出 2，准确提示摘要或覆盖键不匹配，均无 TSV 输出。**最终判定：同压支撑点、两类反控制和跨政策对照通过独立复验。**
