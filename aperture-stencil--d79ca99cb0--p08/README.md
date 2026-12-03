# Aperture Stencil

给定一份 DS9 区域文件和图像的宽高，生成能在 DS9 或 Astropy 中打开的二值 FITS。每次编译得到一个独立目录，内有掩膜、原始区域和逐图形像素审计。适用于先检查源区与遮挡区，再把掩膜用于同一图幅的科学数据。

## 运行

需要 Python 3.11 或更高版本。核心工具只用标准库。从本项目目录执行：

```sh
python3 stencil.py compile examples/field.reg --width 28 --height 20 --output my-edition
python3 stencil.py probe my-edition 14 10
python3 stencil.py probe my-edition 5 7
python3 -m json.tool my-edition/audit.json
```

样例中两个包含区的并集为 111 个像素，两个排除区实际去掉 18 个，最后选中 93 个。第一处查询同时落在第 5 行的椭圆和第 6 行的排除矩形内，输出 `"selected": false`。第二处仅落在第 7 行的圆内，输出 `true`。已生成的 [示例 FITS](examples/edition/mask.fits) 和 [完整审计](examples/edition/audit.json) 可以直接检查。

真实数据使用与当前图像完全相同的 `NAXIS1` 和 `NAXIS2`；在 DS9 保存区域时选择 `image`。若裁剪、换帧、翻转或重采样了图像，请先在目标图像导出对应的区域。FITS 掩膜仅包含像素阵列和基本头部，无天球 WCS；行序从 image 的 y=1 开始。使用 Python/Astropy 打开后，坐标 `(x,y)` 对应数组 `data[y-1, x-1]`。选中为 1，未选中为 0。

## 区域语言与采样

| 写法 | 参数与采样 |
| --- | --- |
| `circle(x,y,r)` | 半径 r，像素中心到圆心的距离不超过 r |
| `annulus(x,y,r1,r2)` | 两条边界均包含，0 < r1 < r2 |
| `ellipse(x,y,a,b,angle)` | a、b 为半轴，angle 从 +x 朝 +y 旋转 |
| `box(x,y,w,h,angle)` | w、h 为全宽和全高，角度方向同上 |

必须显式写 `image`。一行可用分号分隔坐标帧和形状。可用浮点、负数或科学计数法的纯数字；旋转角的单位是度，缺省为零。支持带括号逗号分隔参数和空格分隔参数；支持普通注释、全局绘制属性、`include=0/1` 以及显式正负号，正负号优先。半径和尺寸必须为正，参数绝对值上限 10¹²。physical、天球帧、混合单位、复合表达式及表外形状在解析阶段报错。

整数 (1,1) 是第一个像素中心。边界中心按闭图形计算；矩形与椭圆先按 180° 周期归一，交换轴时共享三角系数。普通点以双精度筛选；边界附近用 80 位十进制重算，归一化阈值留 10⁻⁷⁴ 的舍入余量。等轴椭圆使用圆的距离规则。像素只计算中心是否入选。先合并所有包含区，再扣除所有排除区，前后顺序不改变选择。只有排除项时，初始集合是整幅图；完全在图外的形状覆盖数为零。报告中的 `unclipped_analytic_area_pixel2` 是单个图形的连续面积，`centers_in_frame` 是它覆盖的图内像素中心数。像素可能落在多个图形内，应从 `selected_pixels` 读取最终选中数。

## 保存与复查

每版目录包含 `source.reg`、`mask.fits`、`audit.json`。父目录必须已存在，目标目录必须是新名字。同一图幅可分别生成 `edition-a`、`edition-b`，使用同一组坐标运行 `probe`，检查每版的成员关系。编译在同一文件系统的临时目录中写完后再发布。输入错误或已存在的目标都会以退出码 2 报告；查询时核验原始区域与 FITS 的 SHA-256，再从文件读取像素并返回命中的源行。若旧版 FITS 的某个边界点与当前源码规则出现差异，查询会同时显示已存像素、当前判定和重新编译提示。

## 比较两个版次

若移动了遮挡区或扩大了源区，用 `compare 旧版 新版` 查找像素何处变化。两个版次需来自同一张图的同一像素网格。工具校验宽高、FITS 头部、源文件和掩膜摘要，并从真实像素重算各版选中数。相同尺寸的图像也可能使用不同的裁剪原点或坐标变换；配准关系由分析人员确认。

```sh
python3 stencil.py compile examples/field-revised.reg --width 28 --height 20 --output revised
python3 stencil.py compare examples/edition revised --output change-review
python3 stencil.py probe examples/edition 14 7
python3 stencil.py probe revised 14 7
```

本例由 93 点增至 101 点，保留了原有 86 点，新增 15 点、移除 7 点。第一个移除点 (14,7) 在旧版属于第 5 行椭圆；移动遮挡区后，它也落在新版第 6 行排除矩形中。交换两个版次会对调新增与移除。

| 产物 | 用法 |
| --- | --- |
| [changes.fits](examples/difference/changes.fits) | 在 DS9 检查带方向的变化，像素 0 为未变、1 为新增、2 为移除；第一行是 image 的 y=1 |
| [spans.csv](examples/difference/spans.csv) | 每行给出某种变化连续的一段像素，坐标从 1 开始，x_first 和 x_last 两端均包含 |
| [comparison.json](examples/difference/comparison.json) | 查询两类变化的数量、包围盒和首个坐标。Jaccard 等于交集/并集，双方均空时记为 1 |

省略 `--output` 可只在终端或管道中获取 JSON。首个坐标按先 y、后 x 的顺序查找，对应方向无变化时输出 null。差异编译分块读取 FITS；即使一个连续区间跨过分块边缘，CSV 仍会给出一个完整区间。输出目录需使用新名字。

## 验证与研究

```sh
python3 -B -m unittest discover -s tests -p 'test_core.py' -v
python3 -B -m unittest discover -s tests -v
python3 -B evidence/reproduce.py
python3 -B evidence/verify_difference.py  # 需要系统 libcfitsio
```

第一条重跑 V0 的四个边界样本。完整测试还包括独立 CFITSIO 核对（系统需有 libcfitsio，缺少时此项标为 skipped）。对照测试从 CFITSIO 获取四个原语的成员关系，再由 CFITSIO 读取本工具的 FITS，覆盖 1,008 个像素判定。测试范围、研究来源、样例授权和逐轮输出见 [设计记录](docs/design.md) 和 [轮次记录](docs/rounds.md)。

## 独立验收与本批展示

[已审源码、发现与复验](REVIEW.md) · [批次交付记录](../_lab/batches/20261202-d79ca99cb0/DELIVERY.md) · [作品展览](../_lab/batches/20261202-d79ca99cb0/index.html)
