# P03 方法复验结论

独立评审 /root/method 于 2026-12-03 复验 Git 冻结版本 `3a6dd83d337805d1ad8734632852b12f24bc6387`，使用 CPython 3.12.14。V1 的非有限坐标、合法长十进制的计算预算、部分塌缩阳性对照三项均已关闭。原普查及新增 Cx− 整点仿射证明通过复验。

## 复现命令

首条从批次 reviews/method 运行。后续在冻结版本项目目录运行。

```sh
python -B check_method.py P03 3a6dd83d
```

```sh
echo '[[0,0],[1,0],[0,Infinity]]' | python -B study.py inspect --file /dev/stdin
echo '[[0,0],[1,0],[0,0.3333333333333333]]' | python -B study.py inspect --file /dev/stdin
echo '[[0,0],[10000000,0],[0,1]]' | python -B study.py inspect --file /dev/stdin
python -B study.py inspect --file examples/partial-period.json --budget 1
python -B study.py inspect --file examples/partial-period.json --budget 2000000
python -B study.py proof --grid 19 --scale 31
```

5 项作者测试通过，重新生成的案例及观测字节与冻结版本一致。非退化扰动 131 个，其中 107 个 p>1。独立格点枚举在五个三角形的 t=30…35 共 30 组上核对闭点和内点，全部与证书一致。域外部分塌缩对照真分母为 6，最小周期为 3，系数周期为 (1,3,3)。

Infinity 得到清晰的非有限坐标错误。合法长十进制的真实分母为 10¹⁶，预算估计超限立即退出。分母为 1 但横跨一千万单位的窄三角形也在数点前以 260000054 次预估访问拒绝运行。以上均退出 2 且没有回溯。部分塌缩对照在预算 1 下报告预估 546 次，预算 2000000 下正常返回，说明用户可显式放宽。

另在 (D,t)=(2,1)、(13,7)、(19,31)、(97,123) 从 proof 实际输出重算顶点像及两次复合，对额外格点 (−3,7)、(16,4) 检验逆变换。冻结代码的线性矩阵上三角且对角元为 −1、1，行列式 −1；平移向量 (tD,0) 为整数，自反性与三顶点对应建立所有 D≥2、正整数 t 的双射。该论证仅推广 Cx− 方向，其余干预频率限定于 D=2…12。预算限额估计扫描访问数，实际耗时还受整数位数影响。未发现阻碍所报告结论的未闭问题。
