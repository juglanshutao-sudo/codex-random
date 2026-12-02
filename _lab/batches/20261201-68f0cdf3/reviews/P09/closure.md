# P09 独立复验

独立复验使用 Git 归档 `c44d70e7cf6f8e57d48e985e557eb2abdc1fe722`，任务 /root 未参与程序实现。执行 `python3 -B -m unittest -q` 得 20 项通过。按 V1 复核中的 6 行重建坏 OBJ，CLI 在 --allow-boundary 收到第 1 行非法 1_0、第 6 行引用无效槽位，返回 2。

用 `python3 -B mesh_hem.py examples/collar.obj --allow-boundary` 重开真实导出，36 面、84 边、24 条边界、两个 12 边闭环，退出 0。对 `examples/mobius.obj` 执行相同操作退出 1。输出提供 f5→f6→f1→f2→f3→f4→f5 的六段共享边，穿过 v1/v2 时须翻转一次，绕环回到反向；该分量未给出虚假的修复清单。该版本通过。
