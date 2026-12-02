# P05 独立审查

评审 /root/p06，作者 /root/p05。2026-12-01，Linux / CPython 3.12.14，V1 快照 e5ace64。检查 DESIGN、README、evidence/v1-volumes.json、程序与测试。评审只操作临时样本；未修改产品或作者证据。

- 在项目目录执行 `python3 -B -m unittest -v`，8 项通过。
- 自编字节样本 `#A \r\n\n\f\f,B\n` 通过实际 CLI decode 得到 `⠼⠁⠀\r\n\n\f\f⠠⠃\n`。保存再打开、encode 后与原件逐字节相同。check --width 2 --height 1 --json 返回 1，实测 3 页、2 页符、3 格最宽、2 行最高、5 个格位；报宽度在 1/1/3 和高度在 1/2/1，与手算预期一致。硬链接别名指向输入时输出失败，返回 2，原文件继续可用。
- V1 缺陷 A：在独立临时目录 `os.mkfifo(out)`，再 `decode sample -o out`，返回 0，`stat.S_ISFIFO(out.stat().st_mode)` 为 False。原命名管道被普通文件替换。负责人应在原子替换前识别已有特殊文件，测试保留 FIFO。本测试没有触及系统设备。
- V1 缺陷 B：临时目录 `loop.symlink_to(loop.name)`，再 `decode sample -o loop`，返回 1，stderr 结尾为 `RuntimeError: Symlink loop ...` 并含 traceback；不符合文档的 I/O 返回 2 与简明诊断。建议识别并正确报告循环。
- 以上两项修正负责人 /root/p05。待新快照独立复验。

V2 独立复验 /root/p06。产品 sha256 903b93bbbe07489c963b6748f305f56866087e6621d65e2d8015678476fb95e6。重新使用空临时目录分别创建 FIFO、自循环链接和原始样本。两种输出均返回 2，stderr 分别说明需要常规文件和无法解析路径，均无 traceback。FIFO 类型、循环链接及输入字节保留。产品 10 个测试通过。V1 两项缺陷均已关闭。

V3 独立终审 /root/p06。产品 sha256 7f24c9d8c7a2c1a28c325569314524385cd6453b2c4b91e86338177b71c05fa4。再次用自编双页样本，第二页第 1 行为三个字节 C、空格和 #。分别在 BRF 原件和 decode 后保存的 Unicode 文件上运行 inspect --page 2 --line 1 --cell N --json。N=2 时两者都返回 U+2800、空点列表、上下文起点 1；N=3 均为 U+283C、点 3/4/5/6、上下文 C #；N=4 均退出 1 并准确提示行宽 3。回归测试 13 项通过。原始目标、转换、出版维度、错误处理与新增检查入口通过本次独立软件审查。真实硬件压印未实测。签署 /root/p06。
