# P14 V3 独立复验

评审人为 P16 负责人，未参与 P14 开发。受审提交 `f2d583dbfd42d582cc44620265dad71307a34719`。用 `git ls-tree -r` 列出目录树，将 42 个文件的原始字节逐个按 Git blob SHA-1 校验后复制到临时目录。所有命令使用该副本和独立输出目录。

## 盲读新图

先单独打开 experiment.png 与 transfer.png。主图能直接读出种子 47 在联合扰动中平均 177.12 步、15/24 到顶；顺速度均步 188.75、22/24 到顶。表下注明失败计 200、每种基线显示一次。图 B 的灰块、紫块分别表示全零和最高值并列，黄色代表滑行唯一最高。图 C 的目标线现有中文标记。迁移图的同一列对应同一起点，可看出种子 47 单独加陡和单独加阻均 24/24，联合时 15/24。图中结果仅限四个离散环境和这些固定起点。

## 原问题复验

- 运行 `python car.py eval examples/SARSA.47.json --condition headwind`，读得学习 15 成功、9 截断、均 177.125；顺速度 22 成功、2 截断、均 188.750。与主图表吻合，可以辨别速度和成功率相反的排序。
- 把初审同一坏档 `weights=[]` 交给 `car.py inspect`，退出码 1，输出“无法运行：损坏的瓦片权重容器”，没有 traceback。
- 运行 `python car.py inspect examples/SARSA.11.json --start=-1.19 --velocity=.069`，三个动作值均 0、记录的活动瓦片 0/8，按并列规则选滑。独立读权重并对三种种子的 120×72 网格分类，种子 11 得左推 2325、唯一滑行 1730、右推 3892、非零并列 30、全零 663。三份统计均与 action-grid.csv 一致。

## 实训与新工作复算

1. `python experiment.py ../rerun` 重训 6×240 回合，examples 中全部 19 个产物与重生成文件字节一致。`python -m unittest discover -s tests -v` 运行 13 项通过；Gymnasium 1.4.0 下的 `python tests/oracle.py` 检查 756 次标准转移，最大绝对观测误差 5.7801×10⁻⁸。
2. 本人将初审的独立方程与瓦片求值脚本扩为四组物理参数，运行 `python ../check.py`。未导入作者模型；从已冻结 JSON 读取权重，复算全部 864 条试次的步数、成败及最高位置；对照种子 11 的 8 条示范轨迹逐步的动作、Q 值和状态。均匹配。四环境 SARSA 到顶次数按标准、加陡、加阻、联合分别为 71/72、72/72、67/72、32/72。各起点的得失和四条件交互百分比按原始 trials 表独立配对并核对全部 paired-effects 行。
3. `python car.py trace examples/SARSA.11.json --condition drag --start=-0.584 --csv ../new-trace.csv` 从另一起点生成实际回放，学习策略 200 步截断，同起点顺速度已先完成。
4. 对新训练的输出执行 `python chart.py ../rerun ../experiment.png` 与 `python transfer_chart.py ../rerun ../transfer.png`。Pillow 对两张重绘图做逐像素 RGB 差分，差分边界均为 None，分别为 1566×1039、1323×1039。

**结论**：在受审范围内，原来的指标歧义、坏存档错误和全零瓦片的解释均已处理，新增单因素及联合扰动的结果能够独立复现。一个不影响数据的索引措辞是 README 把“逐点得失”指至 paired-effects.csv；该文件给出每组得失计数，逐起点原始记录在同一句同时链接的 trials.csv。未在多种字体环境、其他 Python 主版本、其他重力和阻力取值或真实车辆上验证。
