# RoomRotor · V1 独立审查

评审者 `/root/catalog`，未参与本项目实现。2026-12-02 UTC 在 Linux 6.18.64 x86_64、CPython 3.12.14 运行。受审提交 `500d0487aa0b85ee4d1c4724e49aa9f6b5d9c5ef`，项目树 `d40e4e1ee420489471a2d8da4fa300859ed0ec93`，冻结目录 `/workspace/review-6f39c2/500d0487aa/roomrotor--6f39c2--p16`。

**V1 结论为暂缓无条件通过。** 求解、旋转、无解轨迹以及阻塞对检查均通过独立核对。命令行在非 UTF-8 管道环境未满足已声明的 Unicode 输入输出约定。

## 独立核验

先写 `oracle.py`，再读取冻结的项目。它枚举所有无序完美配对，用原始偏好切片判断双方是否会离开现搭档，代码不调用 Irving 规约。四人的全部 1,296 个排序组合中，48 个无解、1,098 个仅一解、150 个有两解。另测两人最小边界、一个四人无解环和独立固定随机种子 `6031202616` 的 500 组六人、250 组八人、20 组十人实例。共 2,068 次求解，穷举判定零分歧，所有给出的配对均属于完整稳定解集合。

逐条从原排序重建有效边，核对提议接收方、拒绝后缀、旋转的次选/末选环、删边和最终表。抽样含一例经过五次旋转的解，以及六例一次、五例两次旋转后才证成无解的输入。另查 6,202 份候选配对，报告中的全部阻塞对及双方四个名次均与独立计算相符。重新排列 JSON 成员键重复求解，所有输出相同。

随附八人成功例经 14 步、两次旋转，无解例经 12 步、两次旋转。两份 CLI 证书均重现仓库样品且通过复核，删除事件、删除应当去掉的边或篡改终态共十项均被 CLI 拒绝。独立审查还从定义确认八人无解例全部 105 种配对至少存在一个阻塞对。对于手写四人三角环，三种配对 `AB/CD`、`AC/BD`、`AD/BC` 分别受到 `BC`、`AB`、`AC` 阻塞。

产品 `python3 -m unittest discover -v` 通过 9 项，`python3 experiment.py` 重现四人全集和其作者抽样的统计。审查对照了 Irving 的 [Glasgow 软件说明](https://www.dcs.gla.ac.uk/research/algorithms/stable/software/Roommates_Ada/READ_ME_Roommates.htm) 和 [matching 的接口与阶段说明](https://daffidwilde.github.io/matching/docs/reference/stable_roommates.html)。本评审的判定基准是定义上的穷举，未运行两套外部软件。十人以上未做全枚举，也未测量渐近性能。

## R1 · 中等 · UTF-8 管道受宿主代码页影响

责任人 `/root/p16`。原始 UTF-8 文件 `examples/two-members.json` 的 SHA-256 为 `d7dc97c95acd4acd0b639ccce92fc912a799f0513587632f4a9b8a52374872c1`。以下两条命令应返回 0，通过 UTF-8 JSON 输出松竹配对，实际均退出 2，标准输出为空。

```sh
PYTHONIOENCODING=ascii python3 roomrotor.py solve examples/two-members.json
PYTHONIOENCODING=cp1252 python3 roomrotor.py solve - < examples/two-members.json
```

第一个错误来自输出端无法编码 `松`，第二个来自管道输入按 cp1252 解码 UTF-8 字节。在 UTF-8 环境两者均可用。建议明确以 UTF-8 解码用于交换的标准输入、编码标准输出，并在更改后用字节型 subprocess 测试两种管道。已向作者及主智能体报告，作者已接受，等待独立 V3 复验。此测量在 Linux 切换 Python 管道编码执行，未声称进行了 Windows 实机测试。

## 复现

从本报告同目录运行 `PYTHONDONTWRITEBYTECODE=1 python3 challenge.py /绝对路径/roomrotor--6f39c2--p16`。审查 oracle SHA-256 为 `5cff84f9ac4c20e46558ba1b2f7e69cde039761cf0d48d2853d5917775d1a2b3`，全部输入有序流 SHA-256 为 `bdb44e643a46c4487019524cfdbff35cec31953fef12d398840eb3105675a5e1`。命令摘要见 `challenge-v1.txt`。
