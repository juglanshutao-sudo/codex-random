# P05 独立复验

评审 `/root`，未改动项目实现。受审代码 `ecfd4bd09c9ac9a0ee2162f711e257feb2d79dc4`。独立归档下运行 `python3 -B -m unittest discover -s tests -q`，14 项通过。重新复制 NotoSansThai-Regular.ttf 两份，默认审计退出 0、报告单一 file.duplicate 警告；strict 退出 1。随后为两份分别写入不同英文 ID1/ID6 和相同简中 ID1。`--locale 3:0x0804 --json` 退出 1，slot.overlap 为 error，地区栏返回 3:0x0804。V1 两项误判均关闭，地区列表可用于定位复核。结论限于静态名称及默认字面数据。
