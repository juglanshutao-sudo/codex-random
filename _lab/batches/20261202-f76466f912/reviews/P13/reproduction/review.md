# P13 独立复核

批次主智能体 `/root` 承担复现与反例检查，未参与该项目实现。初审基线 `d45feaf3`，环境为 Linux / Python 3.12。

实际执行 compare/check、五项测试和故意改坏的证书。黄金用例得到最短 3 步见证、重命名等价例得到五轨道闭包。replay 接受 format=unsupported/version、result=different 且 word 为三个相同 scan 的文件并返回成功；左右两侧均拒绝，而 check 以 2 拒绝该证书。V2 必须让封装证书的格式及分离声明校验一致；V3 应给不同有限名字预算的最短见证或等价证书，以证实二名测试能否遗漏回归。

[执行输出](v1-output.txt)。
