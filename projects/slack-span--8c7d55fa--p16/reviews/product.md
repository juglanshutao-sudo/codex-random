# 垂链量尺独立产品评审

**通过。** 任务 `20261201-8c7d55fa-P16`，批次 `20261201-8c7d55fa`，版本 1.0.0。独立产品评审人 `/root/systems_review`，2026-12-02 UTC。冻结提交 `06f7f1b9123bf64f8c4e5b24d2f5dfdc93c1b8b9`，项目树 `bafb0eb47bce2c0b69520da9838bd785bde7a83d`。审查前检查该提交与工作区项目无差异，由 `git archive <提交>:projects/slack-span--8c7d55fa--p16` 提取单独的临时副本。环境为 Linux x86_64、Python 3.12.14、mpmath 1.3.0、Matplotlib 3.10.8、SciPy 1.17.0。

## 用户入口与实际交付

在隔离目录运行 README 的命令，使用已装依赖。

```sh
python3 -B slack_span.py examples/teaching-rig.json
python3 -B slack_span.py examples/teaching-rig.json --out trial/board-01
diff -rq trial/board-01 evidence/final-sheet
python3 -B slack_span.py examples/teaching-rig.json --out trial/board-01
python3 -B slack_span.py examples/outside-vertex.json
python3 -B slack_span.py examples/near-taut.json
python3 -B slack_span.py examples/rounded-taut.json
python3 -B -m unittest discover -s tests -v
python3 -B verify_oracle.py
```

教学板打印水平张力 3.2099498 N，最大张力 4.8724455 N，两支座竖向力 1.6263557 N、3.6656443 N，合计 5.292 N。±0.002 m 长度窗口给出 3.1954514–3.2246551 N。新目录内 marks.csv、supports.csv、summary.json、profile.png 与发行版逐字节相同，第二次使用同名目录退出 2。只读主目录会触发 Matplotlib／Fontconfig 缓存提示，仍成功绘图。14 项测试通过，原项目弧长域参照的 7 组工况共 147 个站点均通过，最大坐标差 1.55×10⁻¹³ m 以内。

实际打开 PNG，可辨斜弦、下垂实线、13 个站位含两端和双侧支座。左图纵横都以米计，右图横轴改为弧长；张力模、朝右切线的有符号竖分量、恒定水平分量分别有图例。CSV 的坐标、弧长、力均有列名和单位。中文说明正确解释支座对链施力的正负方向。

## 独立解析工况

采用闭式曲线 y=b+a cosh((x−xv)/a) 直接产生端点和弧长，用标准输入运行 `python3 -B slack_span.py - --out trial/<工况>`。分别读回两个 CSV 及 JSON 对照解。令 u=(x−xv)/a，L=a(sinh u右−sinh u左)，每个站位用 u=asinh(sinh u左+s/a) 求坐标，T=wa cosh u，朝右竖分量为 wa sinh u。表内前两行为预设验收曲线，后两行为评审自拟的左右跨外例。

| a、顶点 x、区间、线重和 b | 水平张力 N | 实链最低位置 | 左／右竖反力 N | 最大竖弦距 m |
| --- | ---: | --- | --- | ---: |
| 1；1；[0,2]；2；1.5 | 2 | 跨内 x=1 | 2.3504024／2.3504024 | 0.543080635 |
| 2；1；[0,4]；2；1.5 | 4 | 跨内 x=1 | 2.0843812／8.5171178 | 1.232081867 |
| 2.75；9.25；[3,7]；1.7；−4 | 4.675 | 右端 x=7 | 22.4465553／−4.2662700 | 1.885477870 |
| 4.3；−3.2；[−2,1.8]；2.15；−2.2 | 9.245 | 左端 x=−2 | −2.6136190／13.3416226 | 0.543519737 |

每例检查 25 个等弧长站的六列，共 100 个站点。以绝对误差 10⁻¹⁰ 检查坐标、力、最大竖弦距与其位置。横向支反力相抵，竖向和等于全链自重。最低点与延长曲线顶点在跨外时能区分，右降跨也正确保留负的右支座竖向力。

## 近直线、失败路径与需求

3–4–5 m 斜跨，余长 10⁻⁹ m，近绷紧展开式 H≈w·D²/√(24·弦长·余长) 给出 25980.7621135 N，程序给 25980.7621180 N。±1 µm 区间输出 min_N=821.1734937、max_N=null、touches_chord=true，终端明确解释无有限上界。把长度改为 5 或 4.999 m、令水平跨为零或线重为零，四次均以码 2 返回相应原因，并都没有发布目录。

Princeton CEE 262 实验说明第 13 页先在有坐标网格的板上悬挂自重链，下一步才在七个水平坐标加重。此项目覆盖前一步；导出的等弧长站位是项目为了给链条贴标而选的读数方式。其需求证据属于公开课程材料，计算只覆盖均质不可伸长的悬空柔链；示例和独立曲线均为合成数据，未与学生、实物链或受荷锚具进行实测。本轮没有阻断项。[Princeton CEE 262 实验](https://commons.princeton.edu/cee262/wp-content/uploads/sites/114/2025/02/CEE262-Stress-in-Tensile-and-Compressive-Structures-2-25.pdf#page=13) · [Virginia 静力学课程](https://galileoandeinstein.phys.virginia.edu/7010/CM_01_Intro_Statics_Catenary_Arch.html) · [MoorPy 模型组成](https://moorpy.readthedocs.io/en/latest/structure.html)
