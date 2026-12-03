# P13 · 一次性效应处理器独立评审

批次 20261202-513aa26c7a，任务 P13，评审者 /root/systemqa。被审提交 `03dae2a41efbe0e28103436cc9344cc739b46113`，环境 Linux 6.18.64 x86_64、Python 3.12.14。独立审查对象为该提交的程序、演示和原始简报；项目登记状态单独推进。评审日期为 2026-12-03（UTC）。

**结论**　深层转发、一次性恢复与子句外返回通过所测案例。导出程序存在可复现的源文件覆盖缺陷，需回验。

## 手算语义、命令和读回

从项目根运行 `python3 -B reviews/independent-probe.py` 和 `python3 -B verify.py`。独立探针经真实 run/export/replay 入口执行 24 个新语法树。原回归 7 组通过，其 2,028 个有界程序的结果与直接语义全数一致。见[独立脚本](independent-probe.py)、[实际事件与返回码](independent-v1-raw.txt)、[回归输出](independent-v1-regression.txt)。

- 新案例在外层 ask 和内层 bump 的恢复后分别加 13 和 7，两个返回子句另加 11、5。第一次截获再装回帧 1、2、3，第二次截获再装回 2、10。内层恢复调用拿到 12，外层拿到 30，最后为 43。每一末尾加数只计算一次。另一个用例在内层操作子句丢弃自身句柄、转而恢复词法捕获的外层句柄，手算与实得均为 11。
- 连续两次读在第二次使用第一次应答作为参数，改变初参及返回子句，20 组实得值均等于 `2 × 初参 + 24 + 返回偏移`。同名续延用两次在带 JSON Pointer 转义的 `/handle/ops/a~0~1b/2/add/1` 准确报 used-handle。返回子句自身发出的操作在 `/handle/return/1` 报未处理。正常与错误执行均能重放，删除事件后重放退出 2。
- `machine.py` 的 Machine.run 切取显式栈后缀、恢复时重装同一组帧，而 `reference.py` 的 interpret 使用后续函数。行为核对采用 OCaml 手册的单次、深层约定与 Pretnar 的返回/外送规则。这里覆盖整数 JSON 语言及受测词法层次。[OCaml](https://ocaml.org/manual/5.2/effects.html) · [Pretnar](https://www.eff-lang.org/handlers-tutorial.pdf)

## 待修缺陷

同一目录内把一个只含整数 9 的程序硬链接为另一文件名，再以另一文件名作为 `run --export` 的目标。实测退出 0，原文件中的语法树被替换成含 format、program、limit、result 的整个归档。此后编辑者重开原程序已无法继续正常执行。`resume_frame.py` 第 62 行仅比较解析后的路径，第 68 行直接以写模式打开输出。探针只在临时目录操作。

复验条件为通过同文件/硬链接/不同文件三种导出路径，逐字节确认原程序保留；正常导出可重放，导出失败时原有归档也应仍可重放。此记录仅签发本轮发现。

