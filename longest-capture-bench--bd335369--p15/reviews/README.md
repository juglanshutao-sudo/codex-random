# 独立审查交接

V1 待独立审查。可从项目目录执行 `python3 -B verify.py`，再用自拟飞王局面核对最大数量、延迟移除及全部同长线路。实战入口为 `python3 bench.py replay samples/jansen-wesselink.json --ply 16`。需要逐跃确认时可使用 `--json` 读取被吃格、仍在盘上的待移除格及最终棋面。作者自验在 evidence 目录，此处留给主写者登记独立审查。
