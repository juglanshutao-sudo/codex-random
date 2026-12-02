# 阶段记录

| 阶段 | 目标与实际变化 | 命令、结果与绑定 | 剩余 |
|---|---|---|---|
| V0 | 实现 blob/tree 序列化，实测前缀名、权限、链接和空目录 | python3 -B v0_oracle.py 退出 0。evidence/v0.txt 保存 Git 输出及两份脚本 SHA-256 | 尚无引文解析、路径绑定或回执 |
| V1 | 补上安全目录扫描、引文解析、逐项判定、摘录和 JSON 导出，发布原始 UTF-8 样例与异常夹具 | python3 -B verify.py 退出 0，逐案结果见 evidence/v1.txt。冻结摘要见 evidence/v1.sha256 | 等候独立审查并据实返工；工具对大于 16 MiB 的目标只核对哈希 |
