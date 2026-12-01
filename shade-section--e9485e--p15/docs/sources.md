# 使用依据、参照与授权

2026-12-01 查阅原始机构页面及固定版本实现。样例建筑的窗和檐口为自主设定的教学尺寸，SVG 与 PNG 均由本项目计算生成。

| 来源 | 实查与对项目的影响 | 能力差距及复用范围 |
| --- | --- | --- |
| [PNNL Building America Solution Center](https://basc.pnnl.gov/resource-guides/shading-and-solar-control-windows-and-skylights) | 查看朝南、朝东窗的设计指导，实建住宅的立面示例（图 8 与图 10）和横向伸出不足产生的漏光（图 14）。据此让用户同时比较檐口宽度、深度与窗头净距。 | 该指南还考虑气候、不同构造和全年冷热需求。本文转述设计问题。原网页图片各有单独署名，未搬用。 |
| [EnergyPlus Engineering Reference 25.2，Shading Module](https://bigladdersoftware.com/epx/docs/25-2/engineering-reference/shading-module.html) | 核查太阳方向、阴影多边形相交与受光面积比例的定义。采用单板/单窗解析裁剪，再用独立射线格交叉验证。 | EnergyPlus 能处理建筑多面、热工耦合及其他太阳得热途径。本项目独立编写算法，未复制程序或范例图。 |
| [US Naval Observatory 太阳坐标算法](https://aa.usno.navy.mil/faq/sun_approx) 和[高度方位说明](https://aa.usno.navy.mil/faq/alt_az) | 阅读 J2000 日数、近点角、黄经、赤经、赤纬及当地时角的约定。主实现采用低阶太阳轨道和近似平均恒星时转至地平坐标。 | USNO 页给出轨道近似在 2000 年前后两世纪的精度描述；地面方向还受恒星时、视差、折射等影响。本项目转写公式，无网页正文或第三方代码。 |
| [Reda & Andreas，NREL SPA 技术报告](https://docs.nlr.gov/docs/fy08osti/34302.pdf) 和 [pvlib v0.13.1](https://github.com/pvlib/pvlib-python/blob/v0.13.1/pvlib/spa.py) | 外部程序实际运行 14 个北半球/南半球、冬夏、昼夜参考时刻。Golden 的结果也与 NREL 公布示例及 pvlib 固定测试一致。比较几何高度、真北顺时针方位。 | 高精度 SPA 含更完整的轨道、岁差章动与地面视差处理。本实体只分发坐标测值、原始输入和自己编写的调用脚本；pvlib 按 BSD 3-Clause 许可，原项目保留许可文本。[许可](https://github.com/pvlib/pvlib-python/blob/v0.13.1/LICENSE) |

## 重新生成独立太阳位置

离线自查读取固化的数值表。更新参照时，在可联网、有 NumPy 的环境运行以下指令；用临时目录保存下载文件。脚本在载入前核对固定版本 SHA-256。海拔、ΔT 与 UTC 偏移均写在数据表中；气压为零，比较几何太阳中心。除 Golden 使用报告的 ΔT=67 s 外，其余验证点固定 ΔT=69 s。

```sh
curl -fL https://raw.githubusercontent.com/pvlib/pvlib-python/v0.13.1/pvlib/spa.py -o /tmp/pvlib-0.13.1-spa.py
python3 -B evidence/make_oracle.py /tmp/pvlib-0.13.1-spa.py > /tmp/spa-reference.csv
diff evidence/v1/spa_reference.csv /tmp/spa-reference.csv
```

[上游 SPA 模块](https://github.com/pvlib/pvlib-python/blob/v0.13.1/pvlib/spa.py) · [Golden 案例的 pvlib 测试](https://github.com/pvlib/pvlib-python/blob/v0.13.1/tests/test_solarposition.py)
