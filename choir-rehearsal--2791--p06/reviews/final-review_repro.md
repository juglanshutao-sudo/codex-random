# P06 · V3 最终复验

独立评审人 `/root/review_repro`，未参与设计或实现。提交 `e433cbf2ab15f1b7311b994088f1340725cdbce3`，项目树 `34a3542b28ada423710162d58bc510a17a4af076`，Linux x86_64，CPython 3.12.14。仅在冻结归档的独立副本执行。

**通过。** 原公谱和两项最小反例均已实际导出，用独立 Java MIDI 读取器核对；节选能继承生效速度并在片段起点重新起音。OpenJDK 21.0.13。

```sh
python -B -m unittest discover -s tests -v
python -B research/check_finale.py /tmp/lab2791/external-scores
python -B choir.py export examples/rehearsal.musicxml reviewed-b --bars 3-3 --lane 1
java research/CheckMidi.java reviewed-b/*.mid
diff -qr demo/section-b reviewed-b
```

18 项测试通过，三个固定来源文件共 55 小节、18 个声部/谱表轨，所有小节起点与起关音逐项吻合。上面第 3 小节位置是印刷小节 2。用本人 V1 报告附录的 DumpRepro.java 读片段，B 记号在 tick 0，E5 于 0 起、480 关并再起、960 关，1920 tick 曲终，4,000,000 µs。公开演示文件和重建片段字节一致。

V1 最小 cross.xml 和 fine.xml 直接使用原报告所附 XML。现在两谱表同时在 tick 0 起音，staff 1 声部为 64、67，staff 2 声部为 60、69，均在 tick 480 停止。1/71 拍 C4 的 MIDI 由 JDK 实际读得 PPQ 71、1 tick、7042 µs、1 次起音。进一步把 divisions 改为 32768，export 退出 2，未留下输出目录。处理采用必要分母最小公倍数，保留可用的传统 480 网格。

同一份原来在 P2 第 3 小节报错的 Fauré 文件，当前四条 MIDI 由 JDK 读得起音 54、174、128、30 次，时长均为 21,600 tick、45 秒；另外两份公谱的事件自动比对亦通过。README 指定这三份公开乐谱的 SHA-256/下载线索与版权归属，只在临时空间处理外部总谱；仓内分发的例谱为原创。最终结论限于给定谱例和声明的 MusicXML 子集。
