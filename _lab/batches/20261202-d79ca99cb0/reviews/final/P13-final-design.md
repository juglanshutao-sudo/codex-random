# P13 冻结版独立终验

评审者 /root/design。冻结提交 fafdfbea4fee28d3ae28b10e3b8efae6db457e13，26 个文件逐个与 Git 树的 blob 哈希相符。Linux / CPython 3.12.14，运行 python /tmp/d79-designer-final-p13.py，并在独立冻结副本 /tmp/d79-designer-final/fork-normal--d79ca99cb0--p13 运行 python -m unittest -q，18 项通过。

**原反例已关闭。** 直接读取初评留存的 diamond.trs 和 duplicate-verdict.json，verify 从原来退出 0 改为退出 2，报告 duplicate JSON key: 'verdict'。闭集父边用一个 parent 和转义后同名的 p\u0061rent 也被拒绝。四份真正的旧版 V1 证书都能在新进程重放，覆盖汇合、不同不可约形及两种未知；旧版未知证书仍只验证其临界峰。

**新增不相交闭集证书通过。** 自建嵌在 lens 内的三节点和四节点循环，所有项可继续约简。--depth 3 --states 4 给 nonconfluent，证书的集合大小为 3 和 4，父边实际使用子项位置 [1]，新进程 verify 成功。深度减为 2 或状态减为 3 后两次均为 unknown。两个循环各加入一条到共同 hub 的出口，原临界峰改为 joined。删一个仍可达的成员、父编号指向本身、把步位从 [1] 改根、把新闭集证书伪装成旧格式，均被拒绝。完整路径/未知/两不同正规形与输入边界的初评用例也重跑成功。

测试输入和损坏证书存于 /tmp/d79-designer-final-terms/，日志 /tmp/d79-designer-p13-final-log.txt。有限搜索可认证找到的闭集或共同后继，预算截断保留未知；该工具没有终止性证明，任意规则系统的全局汇合不在本次结论中。本轮未发现新的阻断缺陷。
