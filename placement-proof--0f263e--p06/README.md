# 贴装坐标会签 · Placement Proof

为双面 PCB 交付复核 KiCad 与工厂 CPL。先在每面用两个共同位号拟合刚体，再用第三个或更多独立于拟合的位号检查手性。报告逐个列出可核实的位置、工厂坐标系角差、错面与缺项；每次输出包括输入摘要和文件指纹。

## 运行与体验

需要 Python 3.10+，仅用标准库。从本目录执行。输出目录必须是新路径。

```sh
python placement.py fixtures/duplex/cad.csv fixtures/duplex/cpl.csv fixtures/duplex/profile.json --out my-duplex
python placement.py fixtures/opulo/ftp-top.pos fixtures/opulo/cpl.csv fixtures/opulo/profile.json --out my-ftp
python verify.py
```

前两条演示故意带错，返回码 1 表示有会签事项。0 表示所有输入行按给定约定通过，2 表示输入/运行错误。静态成品可直接查看 [双面比对图](evidence/v3-duplex/overlay.svg)、[逐件结果](evidence/v3-duplex/parts.csv)、[变换证据](evidence/v3-duplex/report.json)。真实板样有单独的[复核结果](evidence/v3-opulo/parts.csv)。

## 接自己的文件

1. 导出含 `Ref,Package,PosX,PosY,Rot,Side` 的 KiCad CSV（允许附加列）或以 `.pos` 结尾并声明单位的 ASCII 位置表。双面须合并在同一张 CAD 表。工厂 CSV 必须含 `Designator,Mid X,Mid Y,Layer,Rotation`。表头大小写无关，支持 UTF-8 BOM、带引号的 CSV 与坐标单位后缀。位号大小写敏感，两表内分别唯一。侧别可用 top/bottom 或 F.Cu/B.Cu。ASCII .pos 的 Package 为单个无空格标记。
2. 按 [示例配置](fixtures/duplex/profile.json) 填写两端单位 mm 或 in。JLC 标准 CPL 用 mm。每面列出至少三个共同且不同的位号；前两个相隔尽量远，余下的至少一个远离基线。优先使用已确认的工艺基准或已独立核实中心的器件。被列作基准的位号不核对器件角度。若基准缺失、重复、错层或前两个重合，应先修正输入。不要用疑似偏位件作基准。
3. 两端每面分别填角度 `sense`（cw / ccw）及 `zero_ccw_deg`（原始角 0 在对应文件数值 XY 平面的逆时针角，+X 为 0，+Y 为 90）。方向已知时，用物理样件或封装图为每个 CAD package 填 `package_offsets` 的 deg 和 evidence；偏置在镜像或旋转后，以目标 XY 平面逆时针为正。缺失约定或封装偏置会标 angle_unknown。示例仅为演示约定，不能直接套用在实板。
4. 运行 CLI。打开 report.json 检查各面 fit 与 holdout 以及两种模型每个点的残差。任一模型必须在所有基准点上满足 fiducial_mm，恰有一个合格才选取。两者均合格为 ambiguous，两者均超差为 inconsistent。模型不带缩放，能暴露单位或基准间距错误。阈值含边界，数值浮点容差为 1e-10。
5. 查看 parts.csv；dx、dy 为实际减预测的毫米差，delta_deg 的区间为 [-180,180)。关联到两端原始行号。厂表漏件保留经核实的预测位置和标记。错面时两面分别画圈和叉，差值留空。核对 CSV 与 SVG 的叠图后，联系库维护人员复核未知封装零位，再回到厂方预览确认极性及实际定位。SVG 每面独立等比取景，悬停图元可读位号和坐标。定位图上的方向异常带预测实线箭头和厂表虚线箭头；下方详图按位号显示转换步骤、包角依据及缺失约定，对照 parts.csv 可回查全部器件。

## 再现与边界

双面测试输入是原创手算验收板。顶面换算为 (50−y,20+x)，底面为 (80−x,12+y)，这里 x、y 已转为 mm。D2 预测 (67.3,18.35)，实际 X 多 0.5 mm；D3 的 45° 变为 135°，厂表归一化为 225°；U1 在目标面调整 +30° 符合有据的封装例外。J7 未给零位，R7 错层，C9、V1 分别只出现在一张表。共线与错误独立点由运行时测试注入。

实板样例使用 Opulo v4.1.0 发布的 83 行位置数据。随附生成器仅模拟厂方的 +90° 旋转和原点变化，并引入两个明确偏差。坐标表相等只证明给定输入及约定相符；物理引脚一、中心定义、相机标定、基板翘曲仍需工程师确认。圆形或对称封装也按完整 360° 比较，不自动豁免 180°。不处理 Gerber、面板拼板、任意缩放、电子表格二进制或相机操作。

[V2/V3 记录、实板再导出与哈希](evidence/stages.md) · [立项与三份外部依据](evidence/design.md) · [上游素材与许可](fixtures/opulo/SOURCE.md) · [V0 几何试验](evidence/v0.txt) · [V1 测试记录](evidence/v1-tests.txt) · [项目原创源码许可](LICENSE) · [独立评审入口](reviews/)

[独立终验与受审提交](reviews/accepted.md)
