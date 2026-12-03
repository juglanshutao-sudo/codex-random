# 阶段记录

| 阶段 | 目标与实际变化 | 命令、结果与绑定 | 剩余 |
|---|---|---|---|
| V0 | 实现 blob/tree 序列化，实测前缀名、权限、链接和空目录 | python3 -B v0_oracle.py 退出 0。evidence/v0.txt 保存 Git 输出及两份脚本 SHA-256 | 尚无引文解析、路径绑定或回执 |
| V1 | 补上安全目录扫描、引文解析、逐项判定、摘录和 JSON 导出，发布原始 UTF-8 样例与异常夹具 | python3 -B verify.py 退出 0，逐案结果见 evidence/v1.txt。冻结摘要见 evidence/v1.sha256 | 等候独立审查并据实返工；工具对大于 16 MiB 的目标只核对哈希 |
| V2 | 复现独立审查的 visit=typo 后新增 origin/visit 的语法、适用性和本地核实状态 | evidence/v2-before.json 与 v2-after.json 的同一引文由 verified 变为 unverified，摘录仍可读取。python3 -B verify_claims.py 的 10 个 CLI 案例及 verify.py 通过，见 evidence/v2-claims.txt、v2-replay.txt、v2.sha256 | 声明的网络可达性与归档存在性仍待外部证据 |
| V3 | 哈希同次读取增量检查 UTF-8、统计 LF，仅缓存选择范围；按摘录字节与行数限制输出 | python3 -B verify_stream.py 在 33,816,593 字节的同一 Git 基线上把 V2 的容量诊断改善为有效的两行中文回执。300 个随机分块小向量、超限、越界、末尾截断与 NUL 均实测，见 evidence/v3-stream.txt。全套回归与当前摘要见 evidence/v3-replay.txt、v3.sha256 | 峰值按 Python 分配计；目录索引仍随条目总数增长，文本摘录上限 1 MiB、4096 行 |
