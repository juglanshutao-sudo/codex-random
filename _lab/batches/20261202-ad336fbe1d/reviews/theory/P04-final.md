# P04 环均值凭证 · 理论终审

**最终通过限定范围验收，终审基线 b5ef4f8b90f353c5c1b2fd6f88bb3719aad8b234。** 7055592b 发现的 T04-F1 已独立复验关闭。整数权多重图的证书生成、严格 UTF-8 交换与独立核验均通过。

独立评审代理 /root/theory，2026-12-03，非人类评审。项目 20261202-ad336fbe1d-P04，作者 /root/p04，首次终审集成基线 7055592b13055fe3672f664eeb854d802e7dc584。逐一核对 58 个项目文件的 Git blob SHA-1，使用隔离副本。环境 CPython 3.12.14、Linux 6.18.64 x86_64、glibc 2.41。项目目录运行 `python -B -m unittest discover -s tests -v`，12 项通过。在报告目录运行 `python -B final_checks.py p04 <仓库根>`，输出含每个字符的退出码、UTF-8 解码结果、见证 ID 和 verifier 结果。[重放脚本](final_checks.py) · [原始输出](p04-final-raw.json) · [首轮报告](P04.md)

- **首轮 T04-1、T04-2。** 从固定终点 g 的原始比值动态取到最大化下标 [3,6]，所选 6 正确。重新构造两个权重为 ±D 的自环，D=10⁴³⁰⁰−1。solve 生成精确均值 −D 和松弛 0、2D，独立 Decimal 解析验证整数，verify CLI 成功重读整份证书。
- **V3 传播及独立反例。** 原环均值公式以 SCC 为单位；新构证按缩点 DAG 的拓扑顺序处理入边标签，在局部无负环的前提下至多 r−1 轮足以完成 r 顶点分量的内部最短路，再向后继传递一次。全图势差在环上相消，构成所报下界，等号环给出上界。除作者以零均值构造的图以外，独立生成 11、19、43 点带跨分量捷径、杂合 SCC 和严格正松弛的图，均值预置为 7，最短势有闭式答案。两种算法在每图返回完全相同的证书及预期势。SCC/全图扫描数分别为 48/200、101/528、244/1617。
- **原始数据及适用范围。** 重举 20,388 个小图，去除四列实测耗时后逐行匹配全部原始字段。重跑 27 个有序输入，216 条分阶段数据同样逐行匹配全部非计时字段。单大分量时仍可能出现 O(nm) 次松弛；已列例图包含不加速的对照。Karp 的 min-max 公式、LEMON 的求值/取环分阶段以及 Chaturvedi–McConnell 的下标取环反例均获得适当限定，此处研究的速度对照对象为本项目的全图传播实现。[Karp](https://www2.eecs.berkeley.edu/Pubs/TechRpts/1977/Archive/ERL-m-77-47.pdf) · [LEMON](https://sources.debian.org/src/liblemon/1.3.1%2Bdfsg-2/lemon/karp_mmc.h) · [Chaturvedi 与 McConnell](https://www.cs.colostate.edu/~rmm/minCycleMean.pdf)

### 首次终审发现 T04-F1 · 转义边 ID 的证书交换

输入为一顶点、权 0 的自环，ID 分别以 ASCII JSON 转义写成 `\ud800` 和 `\udcff`。这两份输入文件均可按 UTF-8 读取，解析器均接受。当 ID 为 U+D800 时，solve.py 对标准输出编码引发 UnicodeEncodeError，退出 1。当 ID 为 U+DCFF 时，本机重定向的标准输出将该码位写成字节 FF，求解器退出 0，所得证书无合法 UTF-8 编码，verify.py 退出 1。对照 ID U+1F642 可完整往返。问题发生于 JSON 的写出和文件交换，图算法本身的最优值不受影响。

### V4 独立复验和关闭判定

从 b5ef4f8b 另取干净副本，逐一核对全部 60 个文件的 Git blob SHA-1。在该版本重新运行完整的 `python -B -m unittest discover -s tests -v`，13 项通过。对 U+D800、U+DCFF 及 U+1F642 分别采用默认标准流编码和 `PYTHONIOENCODING=utf-16`，共六组。每组均使用真实 solve/verify 子进程。先严格 UTF-8 解码证书字节和统计字节，再独立检查 cycle 与 slack 中的原 ID 和零松弛，核验器成功回放。随后提交两次出现同一特殊键名的非法证书，六组均以 1 退出，错误对象可严格 UTF-8 解码，解析后仍含原键名和 valid=false。[独立字节交换测试](p04_unicode_final.py) · [六组原始结果](p04-v4-unicode.json)

独立脚本 `python -B final_checks.py p04 <V4 仓库根>` 在 V4 完整重跑长整数、Karp 下标、20,388 图、216 条分阶段记录、3 份已知势图和原 UTF-8 反例。[V4 综合重放输出](p04-v4-raw.json)

T04-1、T04-2 和 T04-F1 均已关闭。验收适用于内存可容纳的整数权有向多重图，交换文件采用 UTF-8；孤立代理码位通过 JSON 转义输入。各方法的实测耗时仅代表所列环境和输入。
