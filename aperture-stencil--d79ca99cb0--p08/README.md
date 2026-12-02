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

整数 (1,1) 是第一个像素中心。边界中心按闭图形计算；旋转形状在浮点比较中给边界保留一个向外的浮点间距，90° 的整数倍用精确轴方向。像素只计算中心是否入选。先合并所有包含区，再扣除所有排除区，前后顺序不改变选择。只有排除项时，初始集合是整幅图；完全在图外的形状覆盖数为零。报告中的 `unclipped_analytic_area_pixel2` 是单个图形的连续面积，`centers_in_frame` 是它覆盖的图内像素中心数。像素可能落在多个图形内，应从 `selected_pixels` 读取最终选中数。

## 保存与复查

每版目录包含 `source.reg`、`mask.fits`、`audit.json`。父目录必须已存在，目标目录必须是新名字。同一图幅可分别生成 `edition-a`、`edition-b`，使用同一组坐标运行 `probe`，检查每版的成员关系。编译在同一文件系统的临时目录中写完后再发布。输入错误或已存在的目标都会以退出码 2 报告；查询时核验原始区域与 FITS 的 SHA-256，再从文件读取像素并返回命中的源行。

## 验证与研究

```sh
python3 -B -m unittest discover -s tests -p 'test_core.py' -v
python3 -B -m unittest discover -s tests -v
python3 -B evidence/reproduce.py
```

第一条重跑 V0 的四个边界样本。完整测试还包括独立 CFITSIO 核对（系统需有 libcfitsio，缺少时此项标为 skipped）。对照测试从 CFITSIO 获取四个原语的成员关系，再由 CFITSIO 读取本工具的 FITS，覆盖 1,008 个像素判定。测试范围、研究来源、样例授权和逐轮输出见 [设计记录](docs/design.md) 和 [轮次记录](docs/rounds.md)。
