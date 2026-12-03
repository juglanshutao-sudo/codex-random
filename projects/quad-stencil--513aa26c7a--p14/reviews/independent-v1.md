# P14 · 控制笼细分台独立评审

批次 20261202-513aa26c7a，任务 P14，评审者 /root/systemqa。被审提交 `03dae2a41efbe0e28103436cc9344cc739b46113`。环境 Linux 6.18.64 x86_64、Python 3.12.14、Inkscape 实际渲染，2026-12-03 UTC。

**结论**　五价内点、共享边、多层权重和单点变形回放通过。正方形旋转到特定方向后，输出网格仍可读，但并列预览失去全部面的可辨面积，需修正取景。

## 先看成品与自选输入

打开随附实渲 PNG 后先记录了闭笼的独立观察。左侧立方体与右侧收圆轮廓用同一尺幅，边和角的收缩可以直接比较，局部四边面线条可辨。这个示例只展示闭合曲面。见[首次看图记录](independent-v1-visual.txt)。

在项目目录运行 `python3 -B reviews/independent-probe.py --png /tmp/p14-reviewed-oblique.png` 与 `python3 -B test_workflow.py`。独立脚本只通过公开 CLI 交换 OBJ、JSON 和 SVG，未导入几何模块。另用 Inkscape 实际渲染了新输入。原 7 组端到端回归通过。见[探针](independent-probe.py)、[实测输出](independent-v1-raw.txt)、[原回归](independent-v1-regression.txt)。

- 以单位五边环加高为 3 的中心点组成开口五价锥。按 CGAL 的面点、边点、一环规则与 OpenSubdiv 的边界约定，中心首级 z 应为 2，环首点 x 为 0.75 + 0.25 cos(72°)。两模式分别实得 1.9999999999999996 与 0.8272542485937369；共享内边 25 条、单侧边 10 条，所有双侧边绕序相反。各环点邻接两面，保角规则也允许其移动。[CGAL](https://doc.cgal.org/6.1.1/Subdivision_method_3/index.html) · [OpenSubdiv](https://opensubdiv.org/docs/subdivision_surfaces.html)
- 三级为 261 点、240 四边面，以三轴仿射变换再偏移单个控制点。独立按每个权重行重算导出点，再与从编辑后控制笼新建网格比较，两个最大坐标误差均为 0，权重和最大误差为 2.23×10⁻¹⁶ 以内。query 第 17 点与表一致。反转控制面绕序后重放退出 2，未发布错误 OBJ。`surface.py` 的 refine、evaluate 与 `quad_stencil.py` 的导出和重开组成这条实际路径。

## 待修缺陷

独立探针把边长 1 的正方形以两个正交方向放入三维，其中一边与预览视线平行。输入面面积为 1，一级导出正常得到 9 点 4 面。左右渲染最终均只剩一条水平线。输入和四个输出面的 SVG 包围框高度全部为 0px。见[实渲截图](independent-v1-oblique.png)。`preview.py` 第 12–21 行以最小坐标轴跨度识别平面，斜置面落入固定三维视角。

复验应使用同一斜置输入，左右栏均显示可辨别四角和四边面的面积，继续共用投影与比例；原闭笼演示仍清晰。亦建议加一个近侧视角样本，检查没有严格共线时仍可辨。评审覆盖离线 OBJ/JSON/SVG 工作流与上述两次实际看图。

