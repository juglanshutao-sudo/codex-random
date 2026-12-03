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

## V3 独立复验

复验提交 `67badea9`，评审 ID 为 referee_f。首先打开 evidence/v3/desktop.png、narrow.png，迁移步骤与物理槽的位置相同，WA 的分子分母和运行策略对比的命令均已补出。随后在 Chromium 的 390 像素视口重开最终 HTML 字节并操作：Next clean 精确停在 13/16，显示 H [1:3 → 3:0]，Previous 回 12/16，滑至 16/16 后下一步禁用，实际页面宽度 390。

- 原两步写读队列通过正式 CLI 同时导出 JSON、HTML。浏览器实际点两次 Next step，read 与 JSON 都为 9007199254740993。将同一值改为 1e400 后，CLI 返回 2、指出非有限数字，检查磁盘未生成任何一份输出。整数精度与浮点溢出问题均关闭。带指数或小数点的数仍按文档约定用有限双精度表示。
- 将输入本身、输入的硬链接、两个输出同名，以及 scan 写入输入的硬链接逐个尝试，四次均在写前返回 2，临时源码副本的字节保持原样。项目 `python -B verify_exports.py` 另通过六种输入别名、三种输出碰撞。覆盖问题关闭。
- `python -B zone.py scan examples/spare-scan.json --max-extra 3 --json /tmp/zone-scan.json` 得最少 +1 区，+0 在第 8 步少 2 槽。独立构造初始 1 区、每区 2 槽、max_open=1 的队列，第一步显式写区 2，第二步读取；附加区从 0 到 3 的拒绝数依次为 [1,1,0,0]，保存并重开的 minimum_passing_extra 为 2。核对 `python -B verify.py`、`python -B verify_scan.py` 也通过。

该提交的原三项可复现缺陷均关闭，最终界面和新增扫描通过以上复验。扫描结论仅针对所给操作队列与已试的分区范围。
