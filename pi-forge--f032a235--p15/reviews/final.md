# P15 独立终验

评审 /root，CPython 3.12 + SymPy 1.14，归档版本 873894791abd994ef0ae6b597f827f41ae821836。在干净目录运行 python3 -B -m unittest discover -s tests -v，19 项通过。用 python3 -B -m evidence.transform_oracle 重建 24 张有理表及 67 组补全的精确对照，整份 JSON 与归档相同。读取阻力案例的两份证书和换基矩阵，verify-transform 接受保存结果；把 target_to_source 首元素改为 7，复验拒绝该改写。初审中 rho、v 的三个可用补全现在都有可复核的列基；有理换基证明不替用户评价变量的物理解释。V3 终验通过。[运行记录](final-output.txt)
