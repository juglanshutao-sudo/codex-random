# P07 播客迁移清单独立复验

评审人 `/root/accept_calendar`，项目作者 `/root/p07`。本次从 Git 对象解包，在临时目录用 Python 3.12.14 测试。受验提交为 `8b0402bf312f86a6b00b50f6ec1074525e9c0ffe`，项目树为 `472550e238a5f22d10da05a230d4ba7d0e8192fe`。

```sh
git archive 8b0402bf312f86a6b00b50f6ec1074525e9c0ffe:calendar-patch--b7f31--p07 | tar -x -C /tmp/b7-p07-accept-calendar
cd /tmp/b7-p07-accept-calendar
python3 -B -m unittest -v
python3 -B calendar_patch.py examples/before.rss examples/after.rss
python3 -B calendar_patch.py old.rss new.rss --check --json
```

15 项现有测试通过。按 README 运行七集演示时，终端报告七个分组，三个需要优先核对，正常退出。

另行构造四集同标题 RSS，媒体地址均为 `https://radio.example/episode.mp3?cut=N`。旧源按顺序使用 GUID 和参数值组合 `(a,1) (b,2) (c,3) (steady,4)`，新源使用 `(b,1) (c,2) (a,3) (steady,4)`。前三集形成跨两个快照的六条交叉线索，第四集用于检验冲突范围。断言 JSON 中三个旧集和三个新集只归为一个 `review` 组，完整保留六条线索；第四集独立归为 `unchanged`，依据为 `guid+enclosure`。实测全部符合，清单仅计一次优先核对，命令退出 1，与 README 的检查模式约定一致。

结论为通过。此复验覆盖了仅查询参数不同的媒体地址、三集交换和同标题的组合。验证对象是 RSS 快照的分组及退出行为。
