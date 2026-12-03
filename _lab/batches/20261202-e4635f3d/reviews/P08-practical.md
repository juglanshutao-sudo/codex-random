# P08 折弯试片账 · 首轮独立实用评审

评审人 `/root/secondbench`，冻结提交 `9cb47fe31a1161d9a0dfaeafe2361f9c0954f12e`。按 Git 树核对 `coupon-fold--e4635f3d--p08` 的 28 个文件后，在独立临时目录以 Python 3.12.14 标准库操作。本轮结论为需要修复正负折向与板面工况的相容性。正常样例尺寸与独立切线几何一致。

## 从量尺单到复开的尺寸包

```sh
python3 -B fold.py inspect examples/config.json examples/coupons.csv
python3 -B fold.py lock examples/config.json examples/coupons.csv f.json
python3 -B fold.py unfold f.json examples/offset.json std
python3 -B fold.py unfold f.json examples/offset-inch.json inch
python3 -B fold.py unfold f.json examples/overlap.json retry
python3 -B fold.py unfold f.json examples/offset.json retry
python3 -B fold.py reopen std/calibration.lock.json
python3 -B fold.py unfold std/calibration.lock.json std/plan.json reopen
```

- 实际逐片输出中，A90 纳入 4 片，平均 BD 2.23009 mm，K 0.40000；B60 纳入 3 片，平均 BD 0.93896 mm，K 0.36000。A-05 的错误量尺与 X-01 的异刀模分别保留剔除和隔离记录。数据来源在配置与尺寸单上均标为合成。
- 以外虚交尺寸合计 95 mm 独立减去两折扣除，计算用 `6 − π×2.4/2` 和 `5tan(π/6) − π×1.86/3`，得 91.8309472836 mm。公制与英寸工作流均返回 91.83094728358589 mm；两折 X 为 33.884955592154、56.300429233947 mm。复算下一件标准不确定度为 0.04983305 mm，程序另报条件均值项 0.03851407 mm。
- 实际解析 flat.svg XML 和 bends.csv，折线 X 两列同为 33.8849555922、56.3004292339 mm。SVG 的画布为 95.8309472836 × 29 mm，含每侧 2 mm 页边，切边尺寸为 91.8309472836 × 25 mm。输出 HTML 同时链接复开配置和目标。删除工作目录的原快照，仅从尺寸包内的快照与 plan 重新计算，七个文件逐字节一致。
- 中段缩至 3 mm，展开退出 2，明确指出 L2 需要大于 4.44338 mm，目标目录未产生。随后用合理尺寸在同一目标成功出图。单独把 B2 刀模改为 P88 / V16，退出 2，错误指向 B2。已存在的 std 受到保护，修改快照来源说明而保留摘要后 reopen 退出 2。

## 优先问题及验收

仅把正常 offset.json 的第二折从 −60° 改为 +60°，保留 B1 的 A inside 和 B2 的 B inside，运行 `fold.py unfold std/calibration.lock.json same-sign.json upup`。退出 0，尺寸包内 B1、B2 均为 UP，却分别使用 A 面在内的 90° 试片与 B 面在内的 60° 试片。此件属于同一未扭转、等宽、平行直线折的截面，沿条带固定行进方向，两次同向曲率对应同一板面在内；调换整件观察面会同时翻转两折。独立检验每行标签和绝对角度，漏掉了这一整件约束。输出的位数或试片离散度无法覆盖选错面工况的误差。

验收采用对照两件。原 +90° / −60°、A/B 面的偏置件继续成功。将后者改为 +60° 且仍保留 B 面，应在出图前指出冲突折号和面或要求用户纠正。另备同一板面在内的 +60° 已锁定工况后，相应的 +90° / +60° 截面可发布。面定义使用显式的物理侧面标识或映射，用户方言标签及整件翻面均应有清晰约定。

## 行业参照与证据限度

- Inventor 的表以板厚、半径和角度组织扣除，建议各单元用实测样件；相邻格可插值。本项目逐格留存原始试片与复算过程，缺工况时拒绝展开；现有全部尺寸精度证据来自合成试片。[Autodesk Inventor](https://help.autodesk.com/cloudhelp/2025/ENU/Inventor-Help/files/GUID-27FD9757-5B40-4528-B361-D9BDFDB2EA4D.htm)
- Onshape 在折表中可改 K、BA 或 BD，也可查看展开模型随修改更新。本项目的折号能跨 CSV 与 SVG 对齐，已独立读回精确尺寸；静态输出没有实体模型帮助发现板面与折向矛盾。[Onshape](https://cad.onshape.com/help/Content/PartStudio/sheet_metal_table.htm)
- FreeCAD 的 Unattended Unfold 复用手工 K 或材料定义表，缺参数会提示配置。本项目用含原量尺的快照完成类似的重开，验证了不能用错误刀模补缺。模型边界限于开口等宽截面及相邻折区，尚无机床压边、远端碰撞、回弹与实际加工验证。[FreeCAD SheetMetal](https://github.com/FreeCAD/FreeCAD-documentation/blob/main/wiki/SheetMetal_UnattendedUnfold.md)
