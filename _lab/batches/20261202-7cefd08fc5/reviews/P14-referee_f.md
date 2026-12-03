# P14 分区回收机独立评审

评审 ID 为 referee_f，角色为普通项目独立评审。被审版本为 V1，提交 `cfe87560`。

## 截图盲审及离线实操

先打开 evidence/desktop.png 与 narrow.png，仅对照登记目标。桌面和手机都看得出争议步骤是第 13/16 条，H 从 1:3 迁到了 3:0。每个槽的编号、有效状态和逻辑键可以顺序读出。手机把 WA 移到第二行，仍可辨认。右上角 greedy 只是状态文字，图面没解释 WA 或切换策略的方法。之后查看 README，确认策略对比从 CLI 进入。

- `python -B zone.py compare examples/diverging.json` 返回 first 为 12 次主机写、3 次复制、15 次物理写、WA 1.250；greedy 为 12、1、13、1.083；两组均无拒绝。自带 `python -B verify.py` 完成 20×150 个操作与 24000 次逻辑回读。
- 在 390 像素宽的 Chromium 中重新加载随附 HTML，Next clean 跳至 13/16，显示 Reset Z1 和 H 的两个地址。Previous 回到 12/16；滑杆移至 16/16 后 Next step 禁用，页面滚动宽度为 390。浏览器环境限制直接的 file URL 导航，实测使用从磁盘读回的完整 HTML 字节经 Playwright set_content 打开。

## 可复现问题

1. **导出会覆盖输入。** 在临时目录复制 `examples/exact-fit.json` 为 `src.json`，执行 `python -B zone.py replay /tmp/.../src.json --json /tmp/.../src.json`。退出 0，输入顶层从 geometry/ops 变成 format/geometry/policy/initial/events。再次 replay 同一文件退出 2，显示 trace requires geometry and an ops array。应在写前核对路径与实际文件身份，复验输入与输出相同、软硬链接别名和两个输出相互冲突时保留原内容。
2. **HTML 会把合法整数显示为另一个值。** 最小输入为 `{"geometry":{"zones":2,"capacity":2,"max_open":1},"ops":[{"op":"write","key":"A","value":9007199254740993},{"op":"read","key":"A"}]}`。运行 `python -B zone.py replay trace.json --json out.json --html out.html` 后重开两份文件。JSON 包含 9007199254740993，Chromium 点两次 Next step 后的 read 显示 9007199254740992。映射操作即使正确，也不能用这种回放审计精确的读值。
3. **浮点溢出使整个回放无法打开。** 在同一输入中将数字改成 `1e400`。CLI 退出 0，输出 JSON 含裸 Infinity，HTML 加载时报 Unexpected token 'I' 且回放未初始化。zone.py 的 parse_constant 处理不到普通指数转成无穷大的情况。复验要求精确支持这些值，或在创建输出前清楚拒绝超出支持范围的数字；全部成功输出必须能被标准 JSON 解码器和浏览器重开。

三个问题均已发回负责人。普通数据上的逻辑迁移与读回证据成立。
