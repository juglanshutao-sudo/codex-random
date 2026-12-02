# P08 独立功能初审

2026-12-02 02:11 UTC；评审任务 /root/exchange_finish，未参与开发。git archive 96cd39f959b7a0ef726d1f9fabe456da6b3c9c1b fixture-peel--f032a235--p08，解包到 /tmp/xr2/fixture-peel--f032a235--p08。Linux 6.18.64、Python 3.12.14、NumPy。用 python -B fixture_peel.py examples/bench/measured.s2p examples/bench/ind.s2p examples/bench/right.s2p --left-outer 1 --right-outer 1 --out /tmp/xr2/bench8 走完整流程，10/10 points recovered。独立用 numpy.loadtxt 解实、虚列，与 expected.s2p 逐元素复数比较，最大绝对误差 5.978733960281817e-16。python -B -m unittest -q 为 7 项通过。

**两端都已校准且可逆时，深陷波仍丢点，并可能放大反向通道误差。** network.py:41–49，fixture_peel.py:58–65。随附 probe_matched.py 不调用被审项目的仿真或读写代码。它使用匹配衰减器 a=0.22、b=0.03，两端反射为零，故四个测量参数分别只受 a²、ab、ab、b² 缩放。DUT 真值可直接除回，实验同时涵盖零 S21 和小非零 S21。运行 python probe_matched.py /path/to/project。输出 1/3 points recovered，退出 3。点 1 在测量面 residual=8.346e-10 时通过，恢复 S12=0.27509987354278564，真值 0.2751，DUT 面误差 1.2646e-7。点 2 的 S21 正好零、S12=.2，应能照读 S12，却给 measured: |S21|=0 <= 1e-12；点 3 实际 S12=2e-8，报告 residual 1.3122e-9 超限。三个点的夹具条件数完全相同，约 20.66/1111.11。README 已提示深陷波与测量面残差的边界；该反例给出了可验算的具体程度。建议增加不以 DUT 或测得 S21 为除数的求解路径；保留夹具真正不可辨识时的拒绝，报告所用方法与条件。复验本脚本应在维持原阈值下输出三个点，并与解析真值逐项比较，另用断开夹具确认拒绝未知参数；回归非互易方向和现有十点基准。

**交接凭据缺少输入内容指纹。** fixture_peel.py:77–83 只保存三条可变文件路径、参考阻抗和参数。检查 /tmp/xr2/bench8/summary.json 可确认全部输入项都是相对路径。实验人员换一份同名夹具文件后，原目录无法判断是否为同一次表征。建议记录每份输入的 SHA-256 和解析频点范围；复验路径相同、字节不同的两次执行应得到不同指纹。没有物理台架复测。
