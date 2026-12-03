# V3 · 从领唱选择到回唱练习

V2 补齐包完整性和实选提示。[V1 独立评审](../../docs/reviews/arts-v1.md) 的领唱场景推动了两项新能力。

**带理由重新配词。** 从完整父谱读入，选定一个半节的一至两个重音，可以把次选词重音提升为实际吟唱重音。另一半节有歧义时保留原选择，各角色锁发生冲突时返回具体词位。新版提供可编辑词和调式，账本可连续记录修订；verify 的父版本参数可重放其派生过程。公开示例把终止重音从 still 推至 light，对应最后三个音节的角色与音簇发生实变。将新谱的两份源文件直接投入 point，音轨、GABC 和纸谱逐字节复现。

**回唱练习。** drill 单独提取半节，按给定音区、速度和轮数生成练习音轨，选择加入与练习半节等长的静音段供独唱。线索表逐音对到 WAV 帧，明确音节、角色、实际音高、回唱与换气位置。这些时间来自该次练习的真实音流长度。

## 再现与检查

在项目根运行。常规 CLI 和单元测试只用标准库。最后两条测频脚本另需 NumPy，Gregorio 检查器需安装 Gregorio 6。

```sh
python3 -m unittest discover -s tests -v
python3 tests/oracle.py | cmp evidence/v1/oracle.csv -
python3 pointer.py verify demo/held-light --parent demo/held-still
python3 tests/check_gregorio.py demo/held-light
python3 docs/reviews/arts-pcm-v1.py demo/dawn demo/held-still demo/held-light
python3 tests/check_drill.py demo/held-light demo/echo
```

- [13 项测试全部通过](tests.txt)。回归涵盖旧 V1 包、串包、删除/篡改、错误父谱、连续修订、硬锁冲突、次选重音锁定、另一半节歧义保留、重新用源文件导出、循环速度与静音段。四种子 1000 次独立穷举的 CSV 与 V1 逐字节一致。
- [公开 CLI 日志](public-cli.txt) 记录 dawn/fork/revised 正常路径、short 和未选方案失败、Gregorio 确认、父谱重放，以及逐个删除七份文件、替换四种资产的退出码与文件名。临时目录统一记作 `$RUN`。原始 V1 demo 保留旧格式作兼容样例，另外两本为新格式。
- [独立 PCM 检查](pcm.txt) 用评审脚本复查三个版本。dawn 21 音，旧落点 11 音，新落点 12 音，同谱字最大偏差 0.531 音分。每份的最长内部静音为 0.4951 秒，均位于半节界。
- [变调练习实测](drill-pitch.txt) 中的 12 个提示音在降五半音后，最大偏差 0.215 音分，末词听到 E4→C4。两次回唱窗均为 2.41875 秒，采样值全部为零，与提示乐句等长。
- Inkscape 重新栅格化[修订印样](held-light.png)并实际开图。第一半节 turns. 的连音保留，第二半节 still 标作 PREP，light. 的下降双音与 ACCENT 同列。两半节的换气线、尾线可辨。

当前谱式仍限于两个原创有界公式与人工音节／重音。回唱辅助尚未进行真实歌手的音区、措辞和舒适速度验证。本页为项目作者复验记录，独立 V1 评审原件及其波形脚本保存在 docs/reviews。
