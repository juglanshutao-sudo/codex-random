# P05 普通项目独立验收 · V1

评审人 /root/review_methods，未参与设计或实现。冻结提交 d626ee8d3ad92fafc515e4ae85ed62a7bb9d201f，项目树 0ecba7dc0435cf5db35cd8f25a5ac862507ca34f。于 /tmp/lab2791-methods 的独立冻结副本审核。Linux x86_64、CPython 3.12.14、Inkscape 1.4、Poppler 25.03.0。已实看标准与边界 SVG 经 Inkscape 导出的 A4 单页 PDF 光栅，没有实体打印或暗房曝光设备。

## 正常使用

运行 `bash verify.sh`，其中 8 项 CLI 回归通过；另跑 `python3 experiments/printcheck.py`。7 区卡 PDF 实测 595.276×841.89 pt，49 个黑白格与动作对应；12 区亦为单页 A4，144 格相符。独立用 `inkscape examples/thirds.svg --export-filename=standard.pdf`、`pdftocairo -png -singlefile -scale-to 1000 standard.pdf standard` 实看：A–G 顺序、两栏手录位置、逐行黑格增加和底部选区填写位置均能对上。七区卡依次开灯 8、2.1、2.6、3.3、4.2、5.2、6.6 秒；把每步加给还开着的纸区，最后一栏 32 秒。光栅 SHA-256 为 5df48aeae6f824cdaf3d7fecd59a73e078e55042469948fc691d1ec2eec2e5ad。

复核 `python3 stopstrip.py audit examples/ilford.json examples/reversed.csv --csv`。四区由左到右的总时长为 2、10、14、16 秒，相对计划差 0、+6、+6、0。B 实际收到首轮 2 秒和最后 8 秒，可手算。标准 ILFORD 序列还原 2、4、8、16 秒。中断日志复验得 2、4.35、4.35、4.35，输入越界给 line 3 和退出 2。对照资料：ILFORD 给标准动作，Printalyzer 将动作与时长放在一起，Due Form 已提供打印方案；本项目相对参照的有效增量是允许把非计划动作回放为逐区剂量。

## 必修的实用边界

1. **计划与日志可以错配而仍成功。** `python3 stopstrip.py audit examples/thirds.json examples/ilford.csv --csv` 退出 0，将四区记录当成七区，E、F、G 均声称实际 16 秒。现有两列数据没有计划标识，同区数不同参数同样无法识别。仅据遮盖数与理论步骤猜测会误伤合法中断、补光与错盖。期望新计划、打印卡和可选日志模板共享可抄写标识；显式识别错配，并保留旧两列日志可重放、身份未核实的路径。
2. **合法十二分快慢组合的纸卡读数缺乏净距。** 新建计划 `python3 stopstrip.py plan --base 1501 --step 1/12 --tick 0.01 --bands 12 --out edge.json`，生成 edge.svg，再按上述步骤导成 PDF 和 1000 px PNG。实看顶部 B–L 的秒数贴着单元分隔线；`pdftotext -layout edge.pdf -` 输出含 `1590.25 s1684.82 s`、`1891.14 s2003.59 s2122.73 s`。测量 PDF 中文字边界，B 的 s 结束于 x=121.776 pt、C 的 1684.82 起始于 122.003 pt，仅差 0.227 pt（约 0.08 mm），还要容纳竖线。整页未裁切，正文操作栏仍正确。光栅 SHA-256 为 29ba462381eadc6e316ebcffcd5e62b5c7a8a12a2ed5f614701edb2fb896f409。建议单位放共用标题，或给密集长值换行，并用真实字形边界验收净距。

**判定**：正常计划、实际错盖、重复补光及七区印前通过。两项边界均有具体影响，V3 需用跨计划回放及最密集大数版面验证改动。
