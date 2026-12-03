# P05 整卷同底 · 独立终验

**通过。** 初审的整帧黑端漏报已关闭。实拍单帧试调、整卷内隔离与还原、重新打开交接配方均通过。评审者 `/root/bench`，冻结提交 `26a2456f76a60113415d645fff4a5237a22bb2b0`。操作前逐个核对冻结树中 51 个文件的 Git blob。Python 3.12.14，NumPy 2.3.5，Pillow 13.0.0，tifffile 2026.11.26，rawpy 0.28.0。以下用 `r=/tmp/e463-bench-final` 和 `PYTHONPATH=/tmp/p05-libs`。

**初审反例。** 使用初审同一份 32×32 RGB16 扫描，执行 `init /tmp/e463-bench/scans "$r/r.json" --linear`，再用 `set "$r/r.json" 01 --base-a 0 0 8 8 --base-b 12 0 8 8 --neutral 0 8 8 8 --crop 0 16 32 16`、`lock`、`export`。可见接触表标记 CHECK、output_black RGB，并提示复核片基、裁切及扫描曝光。rescan.csv 有相同记录。独立以 tifffile 读取三通道掩码，各为 512/512 个 output_black，output_white 均为零，正片为 32×16 RGB16。扫描数据仍完整保留。

**真实底片与试调。** 用 `python -B examples/prepare_nef.py /tmp/p05-10-1.NEF "$r/rebuilt.tif"` 重新解码原始 32,792,525 字节 NEF，得到 754×504 RGB16，与包内 TIFF 逐像素相等。以 `python -B rollbase.py` 为入口执行：

```sh
python -B rollbase.py export examples/field.json "$r/field"
python -B rollbase.py trial examples/field.json 01 "$r/trial"
python -B rollbase.py export "$r/trial/recipe.json" "$r/adjusted"
python -B rollbase.py export "$r/adjusted/recipe.json" "$r/again"
```

对照图左边树冠及车外亮部出现洋红提示，右边提示区域缩小，标注跨度从 1.150 到 1.308 OD。读取 702×472 成品、逐通道位图和报告，实际高端越界由 1157/1824/2801 变为 0/0/164。摘要状态从 CHECK 变为 OK，剩余 164 个蓝通道像素仍可追查。重开后正片数组全部相等。

**整卷隔离与恢复。** 先从 `examples/control.json` 导出三帧基线，再 `trial examples/control.json 02 "$r/ctrial" --span 1.73`，导出试调配方。逐通道元素比较显示 01/02/03 分别有 0/58,702/0 项改变。在试调导出物上执行 `set "$r/cadj/recipe.json" 02 --shared-span`、`lock`、`export` 后，三个正片与原基线全部相同。控制组三帧状态为 OK/CHECK/RESCAN。

**剩余边界。** 单张实拍验证了真实图像反转与亮部调整，同卷多帧的隔离验证使用了合成数据。片基取样、近似中性车头区域和线性缩样对色准与微小剪切的影响没有独立色卡真值。结论限于挑片及可追溯交付。本次实测未发现阻塞该用途的遗留项。
