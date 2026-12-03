# 阶段记录

## V0 · 单开面原型

验证最易混淆的边界角点。原型从 fixtures/square.obj 读取单位方片，用独立的单面公式实际生成两套网格，保留全部点位和四边面。命令为 `python3 -B evidence/v0_probe.py`。两组均为 9 点、4 面，平滑首角为 (1/8, 1/8, 0)，保角首角为原点。其余任务包括共享内边、非常规价数、多层模板、查询与输出。原型 SHA-256 为 734fef6e8945e084813bd765ca23e798b6b7198f4813697cab06d90e3866aa73。[原始结果](evidence/v0-square.json)

## V1 · 生成、核对与重放

从单面扩展到完整面一环、共享边、稀疏线性组合、流形检查与有限层细分。正常入口生成一套 OBJ/JSON/SVG，query 查询一行，replay 复用拓扑和模板重算编辑后的坐标。三种输出一并发布，避免部分文件可见。

|命令|实测结果|
|---|---|
|`python3 -B quad_stencil.py build fixtures/cube.obj --levels 2 --out example`|98 个顶点，96 个四边面|
|`python3 -B quad_stencil.py query example/stencils.json 1`|7 个非零影响，控制点 1 的权重约 0.38194444|
|`python3 -B quad_stencil.py replay example/stencils.json fixtures/cube.obj --out /tmp/p14-replay-unmodified.obj`|与 example/mesh.obj 的字节比较一致|
|`python3 -B test_workflow.py`|7 项端到端测试通过，覆盖单点编辑、平移缩放、两扇接触等|
|`python3 -B evidence/measure_example.py`|192 条双向共享边，坐标重构最大距离 0，权重和最大误差 2.22×10⁻¹⁶|
|`inkscape example/preview.svg --export-type=png --export-filename=evidence/v1-preview.png`|960×442 实际图版。打开 PNG 检视，双图对齐、顶面及圆化后轮廓可辨、点面计数可读|

测试前的四组入口断言均因 CLI 缺失而失败；实现后验收扩展至七组。原型和本阶段的冻结摘要随附。此时待独立逻辑与视觉评审，外部 CAD 软件的导入、硬件 GPU 和极限规模性能均未实测。[测试日志](evidence/v1-tests.txt) · [冻结摘要](evidence/v1.sha256)

## V2 · 斜面取景修正

独立评审的单位斜方片在旧视角中所有多边形高度均为 0。先运行评审探针复现，再添加面积回归，修前控制面像素面积为 0，测试失败。当前实现以几何跨度构造支撑面，从控制笼全部顶点到该面的距离判断是否使用正投影。轻微翘曲在最大跨度的百万分之一以内时也使用同一方法，两栏始终共用视角和尺幅。

执行 `python3 -B reviews/independent-probe.py --png evidence/v2-oblique.png`，同一输入的控制面现占 250×250 像素包围框，四个输出面的包围框宽高均至少 93.75 像素。打开实际 PNG，左侧四角、右侧内边和八边轮廓可辨。另以 10⁻⁷ 的轻微翘曲检查正面积与相同比例；`python3 -B test_workflow.py` 共 8 项通过。重新生成二级立方体的 SVG 与 V1 字节一致。退化至直线的几何本身仍可能呈线形。此处是作者复测，待独立重检。[修前](evidence/v2-before.txt) · [修后](evidence/v2-after.txt) · [实际渲染](evidence/v2-oblique.png) · [冻结摘要](evidence/v2.sha256)
