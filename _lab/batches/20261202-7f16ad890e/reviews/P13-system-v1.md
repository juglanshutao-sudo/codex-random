# P13 同伴轮换证明簿 · V1 独立审查

独立评审 systems · 2026-12-03 · 冻结提交 `0c73db2911f57f36f264055c859d36cbd3bd7aee`。以下实验使用冻结文件的临时副本，Python 3.12.14。

## 结论

本次核验通过。包含轮换的成功及无解轨迹都得到独立穷举支持。正确性证据覆盖所列实例，大规模运行的三次时间上界仍是教学实现的限制。

## 求解、进入轨迹、检查配对

- `python -B verify.py` 重现四人全部 1,296 张偏好表及 352 个六至十人随机样本的交叉核对；六人与八人样本均出现第二阶段无解。构造的 12、64、128 人互为第一选择样本均通过。
- `python -B demo.py` 的六人实例在第 7 步留下两个三角形，第 8 步同时删除 AB、AC、BC，显示 A、B、C 空表。原始表上 15 种配对均不稳定。四人偶环在第二阶段留下 A–D、B–C。另运行 `python -B roommates.py check samples/even-cycle.json samples/unstable.json`，退出 1，实际列出 AB、AD、BC、CD 四组冲突；AB 对彼此原名次为 1、2，现室友都排第 3。
- 独立扩展使用 Python Random(713)，成员依序为“人00”至“人11”，每人的完整偏好由 `sample` 排列另 11 人。连续生成 18 份。对每份用临时编写的配对递归遍历 10,395 种完美配对，按原排名逐对计算阻塞，未调用项目的 oracle。对每一份运行 `python -B roommates.py solve profile.json --save trace.json`，再以新进程运行 `replay trace.json --step 0` 和越界的 `--step 999999`。共 17 份有解、1 份无解，记录中累计 22 次轮换；每份返回的成功配对都属于独立稳定解集。18 次越界均返回 2 且轨迹文件保持原内容。

原论文与 Glasgow 作者软件说明支持分阶段处理的背景。Matching 教程的第二阶段以“第二人选 → 对方表尾”入环，并要求删掉环外低优先级边；冻结版在同一旧表上先收集再统一删除，符合该要求。任意大输入的稳定性仍依赖算法与可用内存，作者未验证学生的使用效果。[Irving](https://www.dcs.gla.ac.uk/~pat/jchoco/roommates/papers/Comp_sdarticle.pdf) · [Glasgow 实现](https://www.dcs.gla.ac.uk/research/algorithms/stable/software/Roommates_Ada/READ_ME_Roommates.htm) · [Matching 教程](https://daffidwilde.github.io/matching/docs/discussion/stable_roommates.html)
