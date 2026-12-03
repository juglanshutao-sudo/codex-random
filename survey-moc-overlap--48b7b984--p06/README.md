# 巡天天区重叠清单

两个巡天在天空的什么地方同时有覆盖？把两份 ICRS 空间 MOC 交给命令行，即可写出可供 MOCPy 重读的共同、并合或独有足迹，以及平方度和占全天比例。以 GALEX GR6 AIS 的远紫外和 SDSS DR9 的 r 波段为例，两者共同覆盖 **12,389.18 平方度，占全天 30.0322%**。这个值描述输入发布的足迹，源表的探测概率、同一星体是否同时被观测，需要另外的数据。

## 从两份文件开始

在本目录运行。ASCII 工作流只用 Python 标准库，本次验证采用 Python 3.12.14。输出目录用新名字，防止原件或已有结果被覆盖。

```sh
python moc.py intersection examples/a.moc examples/b.moc --out my-overlap
cat my-overlap/footprint.moc
cat my-overlap/report.json
```

随附的两份输入是**合成样例**。A 故意列出同一父格内的重复覆盖和四个可合并的兄弟格。B 跨越 A 的边缘。交集有四个 1 阶像元，结果为 `1/0-2 7`，末行 `29/` 记录输入声明的最高分辨率，占全天 1/12。已生成的输出在 [demo/synthetic](demo/synthetic/)。

把子命令改为 `union`、`difference` 可分别得到并集、A 减 B。每次都写入一个新目录。可选 `--format ascii|fits|both`。结果目录里有 `footprint.moc` 或 `footprint.fits` 以及 `report.json`。操作失败返回 2。FITS 默认写 NUNIQ；指定 `--fits-encoding range` 可写 IVOA 2.0 RANGE。结果整体发布；其他进程抢先创建同名空目录时，已有目录连同其 inode 一起保留。实测平台为 Linux（libc 提供 renameat2），另有 macOS 和 Windows 的独占改名分支。

## 重现真实巡天和独立数值核对

准备 Python 3.12 环境与网络以安装 FITS 和参照库；之后可用离线文件。下载器以固定上游提交、字节数与 SHA-256 验证两份输入。已有同名文件会先验证。只想读写 FITS 时可仅安装 `requirements-fits.txt`。

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-oracle.txt
python scripts/fetch.py raw
python moc.py intersection raw/P-GALEXGR6-AIS-FUV.fits raw/P-SDSS9-r.fits --format both --out real-overlap
python -m unittest -v
python scripts/oracle.py raw
python scripts/range_oracle.py raw --keep-intersection range-result
```

| 区域 | 占全天比例 | 平方度 |
|---|---:|---:|
| GALEX FUV | 0.68210347 | 28,138.79 |
| SDSS r | 0.36243796 | 14,951.64 |
| 共同 | 0.30032221 | 12,389.18 |
| 仅 GALEX | 0.38178126 | 15,749.61 |
| 仅 SDSS | 0.06211575 | 2,562.46 |
| 两者并集 | 0.74421922 | 30,701.25 |

MOCPy 默认存储的两份 RANGE 亦可直接传入。上面的 range_oracle 命令用 MOCPy 将原始数据改存后调用本工具，再用 MOCPy 比较三项运算的所有区间。真实交集的标准 ASCII、RANGE FITS 和报告已经随附。[RANGE FITS](demo/range-galex-sdss/footprint.fits) · [RANGE 互换报告](demo/range-galex-sdss/report.json) · [结果文件](demo/galex-sdss/footprint.moc) · [面积和输入证据](demo/galex-sdss/report.json)

## 如何检查一份结果

- `inputs.A/B` 给出文件名与摘要，区分声明阶次和文件内实际出现的阶次。真实 FITS 均声明 29，实际最细格分别在第 8、10 阶。MOCPy 0.21.0 读取这两份旧 32 位文件得到 nominal order 13。本工具保留文件头的 29；两种表示的完整空间区间逐项一致。
- `redundant_depth29_pixels` 是输入格子长度之和超出归一化并集长度的部分。重复三次会计入两次冗余。`output_cell_count` 计压缩后的多阶格，`output_range_count` 计统一分辨率上独立连续区间。
- 在 `areas` 下，各区域的 `depth29_pixels` 除以 `depth29_full_sky_pixels` 就是精确面积份额。大整数用十进制字符串保存，便于 JavaScript 等环境无损读取。浮点比例和平方度供展示。统一分母为 12 × 4²⁹，全天天区面积为 129600/π 平方度。
- ASCII 接收空格、换行、可选前缀 s、闭区间和末尾的声明阶次。空集可写 `0/` 或指定阶次如 `29/`。接收冗余或乱序的覆盖格，输出顺序统一。NUNIQ FITS 接收一张带 `COORDSYS=C`、`ORDERING=NUNIQ` 的 BINTABLE，列为未缩放的单列标量 `UNIQ`，类型 J 或 K。旧版使用 MOCORDER，2.0 使用 MOCDIM=SPACE 与 MOCORD_S。支持有符号 32/64 位，无损输出使用 K。
- RANGE FITS 接收 MOC 2.0 SPACE 的单列标量 K 端点表，连续两行给出深度 29 上的 [起点, 终点)。端点须合法、区间有序无交叠，且两端对齐到 MOCORD_S 的分辨率。相邻区间会合并，零行代表空集。报告以 input_range_pairs 登记实际区间数；多阶格数与占用阶次在这种输入中没有存储，报告对应字段为 null。RING、时间/时空 MOC、压缩容器及坐标变换在本版本范围以外。

## 算法、场景和验收

参考深度固定为 29。第 d 阶第 i 格覆盖半开整数区间 [i·4^(29−d), (i+1)·4^(29−d))。NUNIQ 的位长给出阶次，扣去 4^(d+1) 得到 NESTED 像元号。排序去重后，扫描已排序区间求交、并、差。从每段起点依次取可对齐的最大四次幂块，并限制在一个基面内，恢复标准多阶覆盖。每份输入 n 个区间的排序是 O(n log n)，集合扫描 O(n+m)，再压缩按输出格数计。内存随输入和结果增长，稀疏高阶格与全幅低阶面都无需展开全天。

分析者按公开教程通常在 Python 笔记本中加载两张图、调用集合运算并绘制或测量。这里将同一动作变为一次可重复批处理，落盘标准覆盖、两个独有区域的面积、输入数据摘要。源自教程的场景证据和本项目推断的使用便利程度在 [参照与需求](REFERENCES.md) 中说明。

高水平目标是让第三方从任一输出格式完整还原所得区域，并能核对每一个整数区间。验收包括低阶枚举、无损父格回压、输入校验、真实 FITS 三种操作和独立库重读。版本过程见 [V0 验证](evidence/V0.md)、[V1 验证](evidence/V1.md)、[V2 并发修复](evidence/V2.md)、[V3 RANGE 互换](evidence/V3.md)。本工具以足迹作为几何区域取精确集合。对于以源数密度讨论不同分辨率下的非空像元，需另外确定科学工作分辨率。

自创源码、合成示例及文档使用 [MIT 许可](LICENSE)。真实输入文件在 [sources.json](examples/sources.json) 逐项记录来源，仅提供重建脚本；真实示例制品为本项目计算的派生结果。GALEX、SDSS 与 CDS/MOCPy 保留各自原始资料的署名和权利。

[当前版本独立复验、冻结源码与初审记录](reviews/DELIVERY.md)
