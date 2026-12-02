# P05 Keybed Map 第一轮独立审查

版本 V1，提交 `c0f219d98d5f92b7e21936719442c2463673797f`。签署人：独立审查代理 /root/review_tools，2026-12-01 UTC。使用该提交的 git archive 副本，未参与产品实现。

**需求与实物。** 阅读乐器作者调整力度层的维护说明、SFZ 力度条件示例、README、Forge Bells 的 9 区映射以及 sfzmap.py 的已知字段和未知条件处理。作者需要借助一次按键确认究竟会触发哪些采样。官方示例在同一区域混用力度选择与振幅响应曲线。[乐器维护说明](https://github.com/sfzinstruments/MatsHelgesson.MaestroConcertGrandPiano) · [SFZ 力度示例](https://sfzformat.com/opcodes/lovel/)

**用户操作。** `python3 -B keybed.py audit examples/forge-bells.sfz --keys C4..B5 --format csv > coverage.csv`，随后 `probe examples/forge-bells.sfz F4 100 --format json > note.json`。重新打开 CSV 的 9 个矩形并求面积，得到 gap 56、single 1328、layer 140、conditional 1524，恰为 3048 点。重新解析 JSON，F4 重击得到区域 4 及 5，对应 *triangle、*sine。项目 9 项 unittest 通过。

**P2，力度响应被计作触发条件，需修改。** 取四层 kick，键均为 36、力度分界依次为 31、63、95，前三层分别设 amp_velcurve_31=1、amp_velcurve_63=1、amp_velcurve_95=1。运行 `python3 keybed.py audit four-layers.sfz --keys 36..36` 得单区 32、条件区 95。回读 `probe four-layers.sfz 36 63 --format json` 的结果为 definite=[]、possible=[2]、unresolved=["amp_velcurve_63=1"]。该参数修饰增益，每个力度都可确定选择唯一一层。当前的保守处理使实际鼓组的覆盖误判为不确定。将合法的 indexed amp_velcurve 增益控制按播放参数处理，保留字段来源和对未知条件的防守。

**闭环标准。** 四层样例 127 点全部为 single，力度 63 命中区域 2、64 命中区域 3，同时未知的真实触发条件仍判为 conditional。待新版独立复查。
