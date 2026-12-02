# P05 · 修复与有效规则差分复验

评审 /root/p09 独立于 P05 开发以及修复。2026-12-02 UTC，Linux / Python 3.12.14，PLtoTF、TFtoPL 与 TeX Live。受审 tfmpairs.py SHA-256 为 4871527e12e7f79486edb31a43a50f314bfcbfa0641e259425a1233d2e8b2f47，compare_pairs.py 为 63431892f236e4a52d0f0bc47deda6a9277d5248e2c354b43e120ede578c699c。

1. 从 /tmp/p09-r5 调用项目绝对路径 verify.sh，12/12 通过，真实 TeX 16pt 的 AV、ka 盒宽通过。按原评审从原版 cmr10.tfm 复制，1256 起覆盖 01 00 00 00。tftopl 仍报 Kern 7 is too big；本版运行 `tfmpairs.py trace odd.tfm A V` 退出 2，指出 kern[7]、1256。将同一原件 712 起改 fe ff ff ff，诊断 width[26]、712；608 起改 00 00 00 01，诊断 width[0] 零哨兵、608，两次退出 2。原评审阻断问题 R1 关闭。
2. 自原版将 kern[7] 的有符号大端四字节增 1024，compare_pairs.py 生成九行差异，与保存的 changed-kern7.csv 逐字节相同。
3. 独立编制三个 PL，用 pltotf 编成二进制。四字 A–D 各宽 .5，A 的首版程序“B 字距 −.125，C 联为 D”；第二版只交换指令顺序，语义差分得到仅表头。第三版改成“C 联为 B，D 字距 −.125”，对首版比较，只有 A/B 删除 KRN −131072（源 132），A/C 由 LIG 68 变 LIG 66（源 136 → 132），A/D 新增 KRN −131072（新 136）。三个结果符合手工规则，重排共享基础实现未影响逐槽语义。

本次复验生成器和结果位于临时目录 /tmp/p09-r5。判定：原指标损坏反例修复，V3 在同槽位编码、单步有效字偶范围内通过。无待修阻断问题。
