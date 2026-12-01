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
