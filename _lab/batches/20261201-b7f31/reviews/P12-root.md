# P12 独立使用及实现核查
评审 /root 未参与实现。源码提交 8c76e4931946d4014ef53c7042139fafcf92ca4c，项目树 3f818bf7022b48cf7e2dc1baef423f348b84eb1d，Python 3.12/Linux。由 Git 项目树解包运行 python verify.py，全部固定导出和编译/重播检查通过。检查 source→事件→路径及 verified_trace 按源码重执行的路径。

另编写三层程序，依次 translate 7 11、rotate 90、scale 2 3。局部点 (1,4) 和 (-2,1) 手算到 (-5,13) 与 (4,7)，经 CLI run 导出 trace 并使用 replay --format paths 得到一致的结果；explain --step 6 --point 1 4 的来源为第 2、3、4 行。将 trace 第一个 step 改为布尔 true 后重播，退出 2 并提示轨迹不一致。

沿实际查看控制点的流程，若用户从输出 SVG 的设备坐标开始，目前只能反复猜一个局部点传给 --point。建议 V2 补反向探针，对奇异矩阵解释原因，验证镜像、非均匀缩放和层叠恢复；V3 继续深化一个可实测差距（例如时刻/来源比较或曲线几何检查）。冻结版本的正向语义与已申明范围通过；新增能力待独立复验。
