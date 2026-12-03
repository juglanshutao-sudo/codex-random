# P05 普通项目独立功能评审

批次 20261202-f76466f912，评审 /root/qa_literature，负责人 /root/p05，V1 d45feaf3f03ddc00884429152acfcbfe9741ab69。Linux 6.18.64 x86_64，CPython 3.12.14，Git 2.56.1。2026-12-02 在独立导出快照验证 CLI。

抽查公开施工方程，MoDOT 将 185+60.3 back 与 185+24.7 ahead 配对。项目把起点和其他断链列为自造数据，读者可从给定实距复算。见操作日志及测试脚本。[MoDOT §238.4.12](https://epg.modot.org/index.php/238.4_Construction_Surveying#238.4.12_Station_equation)

## F05 · 正查生成的合法标签反查拒绝

在 interval=100、ft、length="2"、start="99999999999999"、direction="inc"、equations=[] 的有效路线执行 forward 1，返回 S01 interior、站号 1000000000000+00。随后 inverse 1000000000000+00 退出 2 并报 invalid station。alignment.py 的 LABEL 只接受最多 12 位整桩，NUMBER 接受 15 位整数，输出又可在路线上继续增长。尽管边界数值大，生成的桩号不闭合直接违反承诺的往返性质。建议保证任何获准路线上的生成标签均可读回，或载入时明确拒绝不支持的全线路段，并核对正负两端、100 和 1000 两种间距。状态待作者修复后独立复验。
