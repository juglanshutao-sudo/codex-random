# P14 普通独立评审

目标为时序标注者检查真区间关系、区分局部闭包与全局可行性，并让同事重放端点模型。评审者 `/root/design`，冻结 SHA `3afd30d65d2230c11a528dd969a2951ac4836271`。Linux / CPython 3.12.14，在 `/tmp/d79-designer-v1/interval-court--d79ca99cb0--p14` 的冻结副本测试，逐文件与 Git 树 blob 哈希比对一致。

运行 `python /tmp/d79-designer-review-p14.py`。独立样本及结果在 `/tmp/d79-designer-intervals/` 和 `/tmp/d79-designer-p14-run.txt`；作者 7 个单测另跑通过。脚本不导入产品，全部经 court.py 的正常命令入口。独立 oracle 依次比较四个端点决定 Allen 关系，在六个秩上穷举三真区间的所有摆法，得到 409 种关系三元组。

- 自拟 prep、run、cool 网络用反向记录 run mi prep、正向 run m cool，并允许 prep 对 cool 为 p 或 o。路径闭包把最后的允许集收为 p；预算 1 输出可行时间线；verify 逐行判定 mi、m、p 全部成立。篡改 cool 区间后正确列出 R2 与 R3 失败，布尔型端点按格式错误拒绝。
- 预算 0 对前述有解网络给 unknown，对严格先于成环的三节点网络仍能立即给 unsat、empty_path。自带 closed-trap 的 close 返回 path_consistent；预算 0、1、19、20 均准确计数并给 unknown；预算 21 搜索穷尽，返回 unsat。复核了路径一致不等于可实现，单独探索预算不推翻闭包结论。
- 以确定种子 170291 另外生成 48 组含析取的三元网络。独立穷举判 42 组有解、6 组无解，CLI 与之全部一致。对 42 个输出模型再用独立端点比较函数检验，均满足每条原始约束。m 与 m 的组合确为 p。试验了区间数 0/1/32/33、负预算、直接覆盖输入，结果与文档一致。
- 与 Allen 教程中的关系组合、W3C 真区间的严格端点语义一致。对已全局穷尽的无解网络，输出只有 endpoint_search_exhausted 和节点数，没有可转发给独立验证器的反证树；verify 的承诺只覆盖 sat 模型，README 已明确此边界。本轮没有发现需要修复的判断或模型误差。三元独立穷举的范围不代表对 32 区间的一般完全性实测，也没有对真实语料进行性能测量。
