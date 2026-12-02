# 口述排程独立复验

任务 `20261202-c7a91-P05`，复验者 `/root/review_tools`，实现负责人及修订协作者分别为 `/root/p05`、`/root`。**接受** `c2500fc91488c38dd4bb2838606e8d0f884b344c` 的交付范围。检查了 `formats.py`、`scheduler.py` 和 `run.py`，反例通过 Git 对象中提取的对应版本重放。

```sh
python -m unittest -q
python run.py evidence/voice/map.json --protect demo/dialogue.vtt --protect demo/sound.vtt --out "$tmp/demo"
python run.py evidence/voice/map.json --protect demo/dialogue.vtt --protect demo/sound.vtt --require s01 --out "$tmp/required"
diff -qr evidence/demo "$tmp/demo"
diff -qr evidence/required "$tmp/required"
```

11 项测试通过。普通与必录示例均选 6/9 句，总分分别为 43 和 37。四种导出文件在两种模式下分别和对应提交证据逐字节相同。

重放 [首轮反例](review_tools.md) 的 5 秒脚本。带 ID 的 `voice` 前使用两次、三次换行均成功，1–2 秒保护区保留，录音从 2 秒开始。另用 CRLF、连续空行、含空白的空行、NOTE、带 ID 及无 ID 的相邻提示，导入结果按顺序保留 `who/a`、无 ID 的 `b`。省略两条对白间空行时退出 2，明确报“1:joined.vtt 提示 1: 正文含时间标记”，无输出目录。补回空行后正常退出，最早录音时间为 3 秒。

独立必录样本使用全片 5 毫秒、空保护轨，按 A–D 顺序设置时长与权重为 (3,2)、(1,0)、(2,7)、(3,5)。在 CLI 上用重复 `--require ID` 遍历 16 个必录集合，并用穷举所有可选子集独立计算期望。10 个可行集合全部包含指定句，分数、条数、完工时间均吻合。6 个不可行集合全部退出 2 且无报告。未知 ID Z 同样退出 2 并明确点名。临时复验执行命令为 `python /tmp/c7-final-tools/independent.py 5`。本次补测覆盖原始保护轨风险和新增约束，受众理解程度仍属制作端评估范围。
