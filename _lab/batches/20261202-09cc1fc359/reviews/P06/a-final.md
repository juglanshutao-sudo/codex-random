# P06 · 甲审 V3 终审

评审甲 /root/review_a 未参与实现。按指定冻结提交 `daa5aa8fdc8b0341beca992f322ea8d5959667c0` 的项目快照单独运行，Python 3.12.14、Linux x86_64。

**A06 关闭。** 用 V1 甲审清单 a-chd.xml，只给 clockj 子卷。CLI 退出 1，输出目录只有 audit.json。报告同时列出 CHD、缺少 tiles-j.u4 与 pattern.u8。三枚普通 ROM 各有结论，一枚命中，另两枚缺失；pattern.u8 的同名错版保留其实际摘要。已验证阻断状态下仍能定位具体缺件。

重跑 `examples/scan_study.py`，389 个非目录成员中，大小筛去 1 个、中央目录 CRC 筛去 384 个同大小干扰片，只对 4 个候选的 8,233 字节计算实际摘要。三片分别用 name、merge、content_alias 重建，ZIP 的 SHA-256 与 V2 相同。19 项公开测试通过。

另外实际执行 `python -B examples/native_demo.py --mame /tmp/lab09-pkgs/mame --zip /tmp/lab09-pkgs/study-supertnk.zip`。MAME 0.276 对原包退出 0、对不全分卷退出 2；移除源卷并仅向 MAME 提供新目录后对重建的 8 片退出 0，报告 1/1 套件通过。原游戏数据未写入评审材料。原生测试验证同机种分卷，父子与 merge 由单独的原创样本覆盖。

本审范围内无待关闭事项。[实际命令结果和复算数据](a-final-evidence.json)
