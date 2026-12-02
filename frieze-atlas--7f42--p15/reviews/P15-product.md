# P15 整数饰带图册 · 独立产品与数学复核

**通过。** 以三种输入生成完整图册、验证证书和导出纸面推导均可由实际 CLI 完成。22 个独立生成的多边形与无除法连分行列式算法逐格一致，覆盖产品上限的两种 256 边形。独立任务 `/root/review_visual/P15-product`；冻结提交 `12a1abeed770ee5eb4c61e29286fd8cd2d101021`。测试位置为私有副本 `/tmp/visual-7f42/12a1abeed7/frieze-atlas--7f42--p15`。Linux x86_64、Python 3.12.14，仅标准库。

## 从用户入口完成的作业

- `python atlas.py --help` 列出 solve、verify、show 和 trace。依 README 对 hexagon.json 执行 solve 写到新文件，由 verify 重开得到 6 个标签、3 次接耳、30 个单位菱形。写出的完整 JSON 与发行样本逐字节相同。`show` 的错列排版与样例文本相同，行首索引能说明循环接缝。运行 `python atlas.py trace examples/decagon.json F A`，得到正反两个索引均为 34，最后两种验证分别为 13+21=34 和 (13×21−1)/8=34，整份文本与发布样张一致。
- 阅读 `frieze.py` 的剖分检查、耳消去、逆向证书、菱形逐行精确整除，`tracing.py` 的三角形加法及 `atlas.py` 的文件与错误处理。另用独立算法验证，以三角面关联数得到 q，令 R[0,i]=0、R[1,i]=1，再对每格算 R[d,i]=q[(i+d−2) mod n]·R[d−1,i]−R[d−2,i]。这是三对角行列式的递推。没有调用被测项目的任何数学函数或它自带的几何标号枚举器。
- 固定种子 15126，依次从 n=3…21、43 的环删除随机耳，另测 n=256 共顶点扇形、两端交替的折线。以原始三角面计数及对角线为参照，对 22 张图、137,010 个行列位置逐格核验。每张均从三种表示走 CLI 得到同一完整 JSON，再以自己的有效耳顺序替换证书送 verify，通过。对每张最大值的两端再实际执行 trace。七边形弦「顶点 3」至 gate-6 得 7；43 边形最大值 1911；256 边扇形得到 254，而折线的「顶点 127」至「顶点 255」为 87571595343018854458033386304178158174356588264390370，两个方向上的索引都能核对。
- `python -Bm unittest discover -s tests -v` 为 10/10。`python -B evidence/census.py --trials /tmp/visual-7f42/12a1abeed7/p15-census.csv` 枚举 n=3…10 的 2,055 个图，n=8 下的 19,448 个必要计数组合中排除 19,316。复算 CSV 与原记录逐字节相同。参考综述解释了正整数饰带与多边形剖分的关系，线上参照另提供按点作剖分。本工具的教育价值集中在可重开的数字证书、标签与纸面推导。[Morier-Genoud 综述](https://arxiv.org/abs/1503.05049) · [Polygon triangulations and frieze patterns](https://karinmja.github.io/integer-friezes/)

## 损坏输入、纠正与重开

独立复验脚本为 `python /tmp/visual-7f42/12a1abeed7/p15review.py`。通过标准输入喂入六种反例，并各自指定同一已存文件作为输出。把六边形完整图册第 3 行最后一格加一，错误定位到 row 2、index 5、顶点 F，左右为 2、2，上下为 1、4，因此行列式为 0。重复 JSON 字段、交叉内弦、相邻耳、错误 trace 端点、反转基三角分别给出 duplicate_field、crossing、adjacent_ears、trace_endpoint、certificate_step。六项都返回 2 并保留原输出 SHA-256 前缀 `3b9a45b73d8f5d527b`。改成有效的 quiddity 后在原路径重新输出，再次 verify 成功。

可用以下数据在新目录复现上述七边形。对其依次运行 solve、verify、show，然后用 `trace 七边形文件 '顶点 3' gate-6`，最后一行可用纸笔核算。

```json
{"vertices":["gate-0","顶点 1","gate-2","顶点 3","gate-4","顶点 5","gate-6"],"diagonals":[["gate-2","gate-4"],["顶点 5","gate-0"],["顶点 5","顶点 1"],["顶点 5","gate-2"]]}
```

未发现阻断文档入口、整数计算、证书复核或错误恢复的问题。终端文字按数值位数决定列宽，大多边形须查看文本文件；实际课堂学生试用与教学成效在本次验收之外。上限测试覆盖两种 256 边剖分，完整穷举范围止于十边形。
