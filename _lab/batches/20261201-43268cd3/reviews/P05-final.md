# P05 · 离线复验

评审者 /root/p15，从 4623b378f4f3d7a477ebd75f6a9579b45abb41f1 单独归档项目，在临时目录使用 CPython 3.12.14 执行。未使用初评的中间输出。

- 执行 `python3 -B -m unittest discover -s tests -q`，11 项通过。另用标准库 zlib 重新构造仅含 `calibration phase 2 notes std:label -1 calibration.html#phase-2 Calibration notes` 的 v2 库；用 CLI 自比，退出 0、unchanged=1。初评的数字标签故障已关闭。
- 对随仓两个 CPython 原始二进制执行完整比较（README 的 --fail-on never 命令）。输入摘要分别以 8745104c、2e3c489c 起始，完整 SHA-256 及项目、版本、条数均与存档吻合。旧库 16733，新库 18683；移除 586、两库均无 0、移动 476、新增 2536、不变 15671，退出 0。针对 python-watch.tsv 返回 1，1 项移除、2 项移动、1 项新增，JSON 与存档一致。
- 按 README 生成 Harbor SARIF，并用独立 JSON 读取获得 inventory/removed 的主要位置 examples/watch.tsv 第 2、3 行，两个关联引用各位于 docs/quickstart.rst 第 24 行与 docs/import.md 第 18 行。完整 SARIF 与样例一致；修复前后关注表分别退出 1、0。未在第三方 CI 界面实际发布扫描。
- 检查 README 的离线命令、输入来源、错误码、限制与交付；两个原始库存和各自 PSF 许可文本齐全。通过此锁版复验。
