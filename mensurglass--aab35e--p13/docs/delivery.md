# 双读谱 · 交付与复验

同一列原创音符按两套记谱规则展开为两个声部，改一个符形就能听到会合点移动。

先听《芦声复返》合奏，再打开编辑器，依次输入 at 25、at 26、ungroup 8 和 at 25。

[演示或可用原件](../examples/reed/mix.wav) · [验证材料](../examples/reed/mix.mid) · [源码与完整使用说明](../README.md)

## 运行

进入本项目目录运行。

```sh
node cli.cjs shell
```

复验命令为 `node verify.cjs`。依赖及可选工具见项目 README。

## 范围与评审

采用文档列出的符形和分组规则。复核覆盖 MIDI、WAV 和播放器回退，未进行扬声器的主观听评。

[作品与工具终审](../../_lab/batches/20261202-aab35e60dc/reviews/final-works.md)。

## 立项依据

[北得州大学音乐理论样卷](https://music.unt.edu/mhte/sites/default/files/qual_sample_0.pdf#page=2) · [Measuring Polyphony 的数字化工作实例](https://martha-thomae.github.io/projects/guatemala.html) · [MuseScore Studio 的有量记谱说明](https://handbook.musescore.org/alternative-notation/mensural-notation-and-mensurstrich)

[立项目标、三个参照与近题差异](brief.json) · [批次交付回执](../../_lab/batches/20261202-aab35e60dc/report.md)
