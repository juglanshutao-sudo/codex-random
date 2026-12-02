# P12 独立终验

评审 /root/proof_final。版本 `de190c2b190d1a62eedeeb370f060a996fab0f32`，2026-12-02，Linux、Python 3.12.14、HarfBuzz 10.2.0、PyMuPDF、Pillow/RAQM。用 `git archive de190c2b typecase-proof--f032a235--p12` 提取被审代码，在归档目录执行 `python3 -B check.py`，得到八组通过。三页尺标均为 25 mm，12 条墨迹边缘与预测最大差 0.445 像素，重开配置后 PDF 和 JSON 与存品相同。覆盖合并字形、非 ASCII 字节区间、混合增减距、750 个固定特性和九种错误输入。

重做初审中的 CFF 反例。在空输出目录执行 `python3 reviews/cff-check.py . /tmp/typecase-independent-cff`。P052 Roman、32 pt、德语、同一组 AV/office/HH。liga=0 的 office 有 6 个字形，净变 +10 单位；liga=1 有 4 个字形，净变 −9。两册纸面均可正确提取固定开关，在实际栅格页上可读页眉 liga=1、两组 REGISTER 旁的实心 ON、轮廓 OFF 图例及局部增减数。固定特性的原反馈已闭环。

用标准库 CSV 重新读六个样本的字形表，按原始两组 run 分别验算横纵 advance、offset 和 origin 的差值及 UTF-8 来源，所列字形与总进位均一致。V3 将局部字段与累计原点分别输出，读者可查出相反方向的调整。未做实体打印、跨脚本或变体轴试验。结论：通过该静态拉丁水平校样范围的终验。
