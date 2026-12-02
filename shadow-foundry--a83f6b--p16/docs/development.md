# 开发记录

## V0 · 先试三张图是否能同时成立

2026-12-01。首要不确定性在图像行序与空间深度的对应。先手绘宽 7、深 4、高 5 的《潮门》，预测从前到后四片分别占 8、12、16、24 格。再在俯视图最前一行中央添一笔，预期会出现唯一矛盾，其正、侧视高度候选集分别为 {3,4} 与 {0,1}。计划用整数格穷举可行性，把 OBJ 面向和封闭性留给第二阶段验证。

```sh
python3 hull.py examples/tide-gate-conflict.json examples/tide-gate.json
```

原始输出如下。

```text
examples/tide-gate-conflict.json (7, 4, 5) 60 voxels [{'view': 'top', 'row': 3, 'column': 3, 'axis': 'z', 'permitted': {'front': [3, 4], 'right': [0, 1]}}]
examples/tide-gate.json (7, 4, 5) 60 voxels []
```

## V1 · 交给创作者的工作流

加入单位四边形边界导出、OBJ 三轴扫描复核、投影校样、逐像素候选集和输入归档。将原稿与矛盾稿分别从命令行编译，打开后者的 SVG 检查叉号落在俯视图底行中央，前两张图分别匹配 24/24、14/14，俯视图匹配 19/20。把冲突格擦除后再次导出，所得 OBJ 与原作逐字节一致。缺失图层和形状不齐在写出前报错，同路径重跑以退出码 2 保留上个结果。

```sh
python3 foundry.py examples/tide-gate.json study-output
python3 foundry.py examples/tide-gate-conflict.json marked-output
python3 test_oracle.py
python3 -m unittest -v
blender -b -t 4 --python-exit-code 1 -P docs/render_study.py
```

独立枚举得到 `256 solids tested; 4096 shadow triples; 166 feasible, 3930 incompatible`。九项测试覆盖空物体、邻接面消除、顶点接触、反向四边形、第三方可读输入、目录重用和两种手绘输入。Blender 4.3.2 以 Z Up 导入模型，射线逐格复核 35 个正视格、20 个右视格和 28 个俯视格，随后使用 CPU Cycles 渲染 [PNG](tide-gate.png)。有向体积的浮点读数为 60.000000000000014，回归断言允许 1e-10 绝对误差。Blender 构建缺少 OpenImageDenoise，渲染关闭降噪。成图中有光照采样颗粒。SVG 以 Inkscape 实际打开并栅格化检查。主工具运行无需这些渲染软件。

尚未进行实体打样或真人可用性访谈。高密度图稿的输出文件可能较大。表面封闭性只描述 OBJ 的几何与拓扑，接触面积、材料应力和实际投影灯光均留待实物阶段。

## V2 · 宽字符标题回归

独立评审在 Chromium 中发现 40 个宽字符的作品名超出画幅。我们用 Inkscape 在原版复现，40 个大写 W 的实际右边界为 x=1282.67，40 个汉字为 x=1225.66，已越过 940 宽的页面。修订后长标题断为两行，按较长行预留字宽；最长 100 字也保留完整内容。以公开命令生成三套校样，再用 Inkscape 测每个标题行的实际墨迹边界，均位于 x=35–903、y=61–126 以内。图中三个页首为真实 SVG 栅格化裁片。运行 `python3 -m unittest test_titles -v` 可复核。[三种字宽校样](title-proofs.png)

## V3 · 为红叉选深度

2026-12-02。Shadow Art 的实例用形变逼近互相矛盾的目标。对方格雕塑，创作者也可以决定保留原稿中的所有墨点，只在其他视图补画。现在可用 `--choices VIEW ROW COL` 列出一条冲突射线的每个候选深度和全部必要新增墨点，用 `--support VIEW ROW COL DEPTH` 选定一个体素，重新雕刻最大外壳，检查实际 OBJ，并输出改图前后的归档与有颜色标注的校样。每个新添墨点均由所选体素承载，先前可行的体素也全部保留。检查其余所有视线后才给出整体可行性。

对《潮门》俯视图第 3 行、第 3 列，实际将五个高度分别编译为独立结果如下。

| z | 增加的目标像素数 | 增加的体素数 | 总体素数 | 剩余矛盾 |
| --- | --- | --- | --- | --- |
| 0 | 1 | 2 | 62 | 0 |
| 1 | 1 | 2 | 62 | 0 |
| 2 | 2 | 6 | 66 | 0 |
| 3 | 1 | 5 | 65 | 0 |
| 4 | 1 | 3 | 63 | 0 |

```sh
python3 foundry.py examples/tide-gate-conflict.json --choices top 3 3
python3 foundry.py examples/tide-gate-conflict.json restored-output --support top 3 3 0
python3 -m unittest -v
blender -b -t 2 --python-exit-code 1 -P docs/check_repair.py
```

Blender 4.3.2 独立导入修订前后的两个 OBJ，用斜向射线的边界交点奇偶性重建各自的 7×4×5 体素。随后对新模型执行三轴共 83 条像素中心射线。原始输出为 `BLENDER REPAIR baseline 60 repaired 62 added [(3, 0, 0), (3, 3, 0)] matching rays 83`。把导出的 `input.json` 重新送入普通入口，OBJ 逐字节相同。用 Inkscape 栅格化并打开 [校样](support-proof.png)，检查前视补墨处的绿框、俯视保留处的绿点和三个黑格计数。同一深度选择可影响其他位置，报告按重新雕刻后的实际体素增量计数。

回归还逐一验证三张 2×2 图共 12 个位置，各有两个可选深度，独立投影单体素预言全部 24 种修订的精确图稿。另有两处独立冲突的样本表明，处理第一处后仍返回退出码 3，剩余的一处保留在报告中。测试覆盖已支撑位置、越界深度和重复加载。只解决单个像素的最小添墨问题；不同深度可能改变连通性，多个矛盾的全局编辑代价需另行评估。
