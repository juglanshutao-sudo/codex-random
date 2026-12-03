# 双面贴片坐标转换台

V3 已通过独立复验。[独立终审与冻结版本](REVIEW.md) · [演示或实验产物](evidence/v3/verified/cpl.csv)

PCB 设计者可将 KiCad 双面贴片位置 CSV 转成装配用 CPL，同时逐颗核对源坐标、换算后的板坐标、底面观察方向和封装零向。输入配置须声明导出单位、是否已对底面 X 取负、目标坐标与角度视角，以及目标原点。交付范围为命令行转换和离线审核，首件仍需由使用方对照实际元件库与装配预览。

## 立项与验收

难点在于区分底面坐标镜像与方向手性，并按明确的器件面角度约定应用零向修正。封装名提供默认偏角，位号规则覆盖封装规则。验收包含双电阻 10°/350°、底面 37.5°、三角板三点手算、英寸导出、原点平移、双重镜像防护、规则优先级、错误位号和重新读取 CPL。

KiCad CLI 支持单独控制单位、钻孔原点和底面 X 取负。CPL 使用位号、毫米重心、层和旋转。供料方零向可能需要额外校准。2023 年已关闭的双电阻报告给出了核对旋转的独立样板。[KiCad CLI](https://docs.kicad.org/9.0/en/cli/cli.html) · [JLCPCB CPL 说明](https://jlcpcb.com/help/article/pick-place-file-for-pcb-assembly) · [Fabrication Toolkit 封装修正](https://github.com/bennymeg/Fabrication-Toolkit/blob/master/README.md) · [双电阻案例](https://github.com/bennymeg/Fabrication-Toolkit/issues/51)

## 试用

Python 3.8+、标准库。下载整个目录后在本目录运行。已包含原创参考板和三份原生 KiCad 位置文件，使用这些文件无需安装 KiCad。

```sh
python3 turntable.py examples/mm.csv examples/profile.json
python3 turntable.py examples/mm.csv examples/profile.json --out triangle-delivery
cat triangle-delivery/cpl.csv
python3 -B -m unittest discover -s tests -v
```

第一条命令把逐位号轨迹写到标准输出，第二条把同一轨迹和装配 CSV 一起写入指定的新目录。目标的父目录须已存在。可在编辑配置后重新预览，导出时选择新目录以保留旧版。JSON 的 unmatched 字段列出未出现的规则键。审核样本见 [CPL](evidence/demo/cpl.csv) 和 [轨迹](evidence/demo/trace.json)。

## 原点、观察视角与规则

位置文件必须为 KiCad 原生格式，至少包含 Ref、Package、PosX、PosY、Rot、Side。标准格式的 PosY 已指向板上方。为自己的设计复制 [profile.json](examples/profile.json)，按导出实际选项填写全部字段。

| 字段 | 约定 |
|---|---|
| input_units | mm 或 in，输出统一为毫米。 |
| bottom_negate_x | 对应 KiCad 的 --bottom-negate-x。设为 true 时先恢复底面的板顶 X。 |
| origin_mm | 新原点相对于输入文件既有原点的板顶 [x,y]，单位 mm。如果已用钻孔原点导出且继续使用它，填 [0,0]。 |
| position_view | top 为双面共用顶视坐标。component 在底面绕新原点的 Y 轴翻板，即先减原点再改变 X 符号。 |
| angle_view | component 为从各自器件面读逆时针角，top 为从板顶读取两面。两种角度均沿封装约定零向起算，底面反转手性。 |
| package_offsets_deg | 按输入 Package 的精确大小写匹配，数值为器件面逆时针偏角。 |
| reference_offsets_deg | 按输入位号精确匹配；命中时单独采用该偏角，设为 0 可取消封装默认修正。 |

方向变换把原始角展开为单位向量，底面在器件面角度基底取相反的 Y 分量。随后在该基底中施加偏角，再按要求表达在目标视角。位置使用实际翻板的 X 反射；方向使用沿用封装零向的角度基底，两者可独立选定。角度四舍五入至六位小数后归一到 [0,360)。示例 D_Index 的 +90° 是测试校准值。项目没有与某一特定供应商元件库绑定。

## 三点人工复核

样板在编辑器的钻孔原点为 (10,20)，编辑器 Y 向下。导出 R1 (13,15)、R2 (17,15)、D3 (16,9) 后，板顶毫米坐标应依次是 (3,5)、(7,5)、(6,11)。三点不共线。D3 的底面器件角由 37.5° 变为 −37.5°，加样板零向 90° 后为 52.5°。如果移动原点至板顶 (2,4)，改用器件面位置视角，三点分别是 (1,1)、(−5,1)、(−4,7)。

用 KiCad 9.0.2 或兼容版本再生 CSV；脚本仅在指定目录生成三个同名文件。

```sh
sh examples/export_native.sh regenerated
python3 examples/v0_probe.py
```

文件索引与阶段证据见 [STAGES.md](STAGES.md)。本项目目录 placement-turntable--09cc1f--p08，负责人 /root/p08。

## 共享规则与严格交付

预览将每个未出现的规则写到终端标准错误流，标准输出仍可作为完整 JSON 读取。导出时，拼错的 D33 会阻止生成整个交付目录。将它改回实际位号后可直接重试同一目标。若配置故意跨板复用，可逐个确认确实属于其他板的键。下例接受缺席的 U7 和 QFN32，其他未出现的规则仍需核对。

```sh
python3 turntable.py positions.csv shared-profile.json --out board-delivery \
  --allow-unused-reference U7 --allow-unused-package QFN32
```

终端列出已确认的键，交付轨迹保留允许列表及全部未匹配键。规则键与输入的位号和封装名区分大小写。

## 用固定参照点检查交付结果

将定版图或校准样板的已知结果按 [参照点格式](examples/triangle-checkpoints.json) 录入，注明来源。每点包含目标 CPL 视角下的毫米坐标、层和角度。转台在写入前用最终六位小数值逐点检查层别、欧氏距离和最短圆周角差，容差包含端点。每个命中点的期望值、实际值与误差会随交付轨迹保存。对实际板件，可从封装引脚标记确定方向，并选择跨两面、远离对称轴的多个参照点；覆盖范围仅限所列元件及采样条件。

```sh
python3 turntable.py examples/mm.csv examples/profile.json \
  --checkpoints examples/triangle-checkpoints.json --out triangle-checked
python3 -B examples/verify_native.py triangle-regenerated
```

第二条命令调用本机 KiCad 从 PCB 重新导出。它故意先声明错误的底面 X 约定，再声明错误的角度视角，最后修正配置，用同一交付路径重试。底面 R2 在两种误配下分别出现 14 mm 的位置差和 20° 的角差。参照由 PCB 图坐标和样板约定手算得出；验证采用给定坐标系与规则，不估计旋转或平移。[重试记录](evidence/v3/native-recovery.txt) · [逐点差值](evidence/v3/verified/trace.json)
