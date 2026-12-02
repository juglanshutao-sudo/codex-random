# P07 磁带翻面单独立产品评审

**裁决：通过。** 任务 `20261201-8c7d55fa-P07`，版本 `1.1.0`，冻结提交 `7d12f64f1f3e9fc803f3b6293674a8f21badf4dd`。独立审查者 `/root/research_question`，2026-12-02 UTC。审查前以 `git ls-tree -r` 确定冻结文件列表，重算该项目 30 个文件的 Git blob ID，全部与冻结树一致。命令在 `/tmp/cedar-question-9apbMn/projects` 下相应项目的临时副本运行，工作环境为 Linux 6.18.64 x86_64、CPython 3.12.14。

## 编排与交付

在项目副本运行下列命令。单元测试 10 项通过，原型枚举 9,360 张曲单、18,056 个合法分界，与逐曲参照的差异数为 0。公开示例录制单选第 4 曲后翻面，A 面占用 14:27.000，B 面占用 14:09.125，去掉跨面的 4.500 秒间隔，组内第 2、6 曲后的分界保持锁定。

```sh
python -B -m unittest discover -s tests -v
python -B study/probe.py
python -B sidebreak.py examples/night-ferry.json --all
python -B sidebreak.py examples/night-ferry.json --format labels-a
python -B sidebreak.py examples/night-ferry.json --format labels-b
python -B sidebreak.py examples/night-ferry.json --stock C24 --format json
python -B check_masters.py examples/proof.json examples/proof-A.wav examples/proof-B.wav
```

A/B 两面的标签各四条，每条三段、以制表符分隔；B 面与存档标签字节相同。A 首曲标签为 10.000–186.500 秒，B 首曲为 8.000–229.250 秒。C24 返回 1，最优分界仍为 4，每面同加的最小容量为 147000 毫秒。以 `sidebreak.py - --format json` 输入另一份评审自拟曲单，四首各 2 秒，中间两曲同名，面内间隔为 1 秒。A 容量 7 秒且有 1 秒首留，B 容量 8 秒且有 1 秒尾留。输出在第 2 曲后翻面，A 余 1 秒、B 余 2 秒，与手算一致。

## 失败路径、实现与范围

`sidebreak.py examples/invalid-group.json` 返回 2 并指出非连续曲组。`sidebreak.py examples/continuous.json --format labels-a` 返回 1 且标准输出为空。母带检查对 8 kHz、640/720 采样帧的 A/B 静音样本返回 0；用 proof-short.wav 换掉 A 面，默认返回 1，报告 −0.125000 毫秒，增加 `--tolerance-ms 1` 后返回 0。源代码逐条核对了跨面空白扣除、平手排序、每面首尾及连续 WAV 的帧数/采样率整型比较。

作者提供虚构曲单、原创生成 WAV 脚本与合成音频。Cassette Express 的 7 分钟/3 分钟对应双面标称 14 分钟的例子确有来源。导出的三列与 Audacity 标签格式相符。实测限本地 CLI、标签文件结构和 WAV 长度；没有做磁带机试听或 Audacity 界面导入。[Cassette Express 制作指引](https://cassette-express.com/master-guide/) · [Audacity 标签格式](https://manual.audacityteam.org/man/importing_and_exporting_labels.html)

