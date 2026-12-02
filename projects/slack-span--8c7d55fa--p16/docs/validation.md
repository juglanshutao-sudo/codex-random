# 版本与验证记录

2026-12-02，Python 3.12.14，mpmath 1.3.0，Matplotlib 3.10.8，独立数值参照采用 SciPy 1.17.0。数值案例全部写入代码或 JSON，运算不使用随机数。下面命令都以项目目录为当前目录，图片用非交互式 Agg 后端生成。Matplotlib 配置目录若只读，可先执行 `export MPLCONFIGDIR="$(mktemp -d)"`。

## V0　异高与跨外顶点的解析证据

开工条件约定用两组可反向构造的曲线和一个跨外顶点验证。其一取 D=2 m、a=1 m 和居中顶点，已知 L=2sinh(1) m，垂度为 cosh(1)−1 m，左右各承一半自重。其二取 D=4 m、a=2 m、顶点 x=1 m，左右端双曲参数为 −0.5 和 1.5。另将 a=3 m 的顶点放到 −1 m 和 5 m 分别检查两侧反力反号。测试直接由已知曲线生成端点与真弧长，笛卡尔坐标和受力逐点比较。5 项通过，含竖直跨和下一可表示浮点长度。[初始缺项实录](../evidence/v0-red.txt) · [通过实录](../evidence/v0.txt)

```sh
python3 -B -m unittest discover -s tests -p test_catenary.py -v
```

## V1　可用计算单

从教学板 JSON 开始，导出刻度、支反力、静态双图和 JSON。9 项测试通过。更换两个支座的受重份额后，总竖向力仍平衡，但验算中的绕左端力矩失败。单个刻度横坐标增加 0.02 m 后，积分对弧长的核对失败。给已有目录再次导出，第二次失败且第一次的图仍在。[测试](../evidence/v1-tests.txt) · [命令输出](../evidence/v1-demo.txt) · [当时的数值结果](../evidence/teaching-rig/summary.json)

```sh
python3 -B slack_span.py examples/teaching-rig.json --out output/v1-replay
```

当前版本会在相同几何和受力结果上附加 V3 的误差区间。

## V2　独立评审

本次作者冻结版本为 1.0.0，等待独立评审。集成测试、数值参照和作者读图属于实现验证。独立评审人、复现命令、发现及修正由实际评审完成后登记。

## V3　近直线长度误差和第二种求解

V1 能给出几何与张力，却没有回答链长只精确到毫米时可相信多大的水平张力。V3 根据水平张力对长度的单调性求误差端点，把“区间内有不可能实现的长度”与“可行部分趋于无限大张力”写入使用说明。教学板的 ±2 mm 给出 3.1954514–3.2246551 N。接近绷直的 3–4–5 算例给出 821.17349 N 至无有限上界。恰好等于 5.000 m 的案例退出 2。小于二进制双精度末位的十进制正余长也有单独测试。另用独立的弧长域力学射击算法核验 7 个常规输入，每个比较 21 个刻度。最大坐标差约 1.55×10⁻¹³ m，最大张力差约 4.58×10⁻¹¹ N，出现在 200 m 跨距的算例。

```sh
python3 -B -m unittest discover -s tests -v
python3 -B verify_oracle.py
python3 -B slack_span.py examples/teaching-rig.json --out output/v3-replay
python3 -B slack_span.py examples/outside-vertex.json
python3 -B slack_span.py examples/near-taut.json
python3 -B slack_span.py examples/rounded-taut.json
```

[14 项测试](../evidence/v3-tests.txt) · [逐工况独立数值对照](../evidence/v3-oracle.csv) · [最终计算单](../evidence/final-sheet/summary.json) · [终端](../evidence/v3-demo.txt) · [跨外顶点](../evidence/v3-outside.txt) · [近绷直](../evidence/v3-near-taut.txt) · [舍入输入与退出码](../evidence/v3-rounded.txt)

实际采用了测试驱动开发的解析用例先行方式、Python unittest、Matplotlib Agg 和 SciPy 的 quad/root。合成试验覆盖了模型内部的数值误差和符号一致性。实际链环的离散形状、刚度、支座接触等物理差异仍需实体试验评估。
