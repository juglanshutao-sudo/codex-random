# 构建作业席

在 GNU Make 配方中执行一批独立的本地命令。每条配方已有一个可用席位。它要同时启动第二个作业时，必须先从父 Make 的 jobserver 领取一个字节。命令结束后，执行器将该字节写回，让兄弟配方也能使用这个席位。

## 开始使用

需要 POSIX、Python 3.9+ 标准库。共享模式接受 GNU Make 的命名 FIFO 或继承的匿名管道。以下命令显式选择传输方式，适用于 GNU Make 4.4+。测试环境为 Linux、Python 3.12.14 和 GNU Make 4.4.1。从项目根目录运行：

```sh
make --no-print-directory --jobserver-style=fifo -j3 -f examples/Makefile
make --no-print-directory --jobserver-style=pipe -j3 -f examples/pipe.mk
python3 src/seats.py --jobs 2 examples/tasks.jsonl
```

前两条命令在 Make 的全局预算内运行。管道模式的配方以 `+` 开头，使 Make 将描述符传给执行器。第三条独立运行，最多并行两项。独立运行默认串行。每个 JSONL 非空行是一项命令的完整 argv，按当前工作目录执行，空行可用作分隔。输入先整批校验，行号从 1 起，参数按原文传递。执行可信命令；需要解释器时在 argv 中明确写出。也可以从标准输入读取清单：

```sh
printf '%s\n' '["python3","-c","print(6*7)"]' | python3 src/seats.py -
```

每项命令的标准输入接到空设备，标准输出和标准错误都写到执行器的标准错误。执行器的标准输出专用于 JSONL，逐项返回原始退出状态，并在最后给出汇总。行之间没有顺序依赖。命令返回非零或无法启动时，其余项目继续。结果中的负数表示子进程被相应信号终止。执行器退出码为 0（全体成功）、1（至少一项失败）、2（配置、输入或 I/O 错误）或 128 加捕获信号编号。

```json
{"type":"task","line":1,"status":"ok","returncode":0}
{"type":"summary","total":1,"counts":{"ok":1},"exit":0}
```

使用 `--events 新文件名` 可保存席位跟踪。事件包含清单行号、单调时钟纳秒数、席位种类与动作。共享令牌另含原始字节的两位十六进制值，成功启动记录进程号。隐式席位只有逻辑上的领取与释放。每个并发客户端应使用单独的事件文件。

## 实现与边界

主程序读取 `MAKEFLAGS` 选项区最后出现的 `--jobserver-auth` 或旧拼写 `--jobserver-fds`。值为 `fifo:PATH` 时自行打开 FIFO；值为 `R,W` 时使用继承的读写描述符。程序检查描述符类型和访问方向，在 Linux 上还检查两端的设备号与 inode。负编号表示 Make 禁用了管道，此时串行执行。已声明但无效的正编号返回 2。只有独立运行可以传 `--jobs`。

命名 FIFO 使用自建的非阻塞描述符。匿名管道保留父 Make 的阻塞标志，检查可读后通过标准库 ctypes 调用 POSIX read。若兄弟配方先取走该字节，临时启用的 25 毫秒周期定时器会中断等待，让执行器及时检查已结束的子进程。read 成功时原样保存字节；超时中断后重试调度。测试通过安排竞争者在可读通知和实际读取之间取走唯一令牌，重现该竞争条件。

隐式作业结束后即可补入新作业，即使共享管道仍为空。每个成功启动的进程携带自己的席位记录；启动失败会立即归还对应令牌。在匿名管道模式下，执行器把同一对描述符按原编号传给受信的作业，递归构建工具因而也能参与协调。GNU Make 的 `-n`、`-t` 和 `-q` 模式均跳过作业执行；查询待运行配方时以 1 指示待处理。

收到 TERM、INT 或 HUP 时，执行器停止领取席位，向当前作业进程组发送 TERM，250 毫秒后向仍存在的组发送 KILL，等待直接子进程结束并归还席位。剩余清单项记为 skipped。SIGKILL、主机掉电或管道本身故障会中断协作协议，无法保证回收。任务应当在其工作完成后再退出，脱离进程组或派生后台常驻进程超出计数范围。此版本面向相互独立的本地任务，未实现依赖图、负载平均值限流、或 Windows 信号量。

## 可复现验收

在干净的项目副本中运行以下命令，无需下载包。测试在项目内创建临时目录并自动清理。以下依次复现 V0 最小实验、FIFO 端到端测试、匿名管道和 V2 回归。后两条输出每组测量的原始 JSON。高描述符回归需要单进程可打开至少 1030 个描述符。

```sh
make --no-print-directory --jobserver-style=fifo -j2 -f v0/Makefile
python3 -B tests/verify.py
python3 -B tests/verify_pipe.py
```

| 场景 | 测量方法 | 本轮观测 |
| --- | --- | --- |
| 两条兄弟配方各启动八个叶进程 | `make -j3`。叶进程持文件锁逐次记进出，首批三个进程全部到达后才开放屏障 | 首批同时来自两组，峰值 3，完成 16 项，最终活跃数 0 |
| 启动失败与退出 23 | 向私有 FIFO 注入 00、ff、37，隐式作业阻塞，额外席位启动缺失程序，另一个作业实际退出 23 | 区分 launch_error 与 failed，四个受控作业同时阻塞时 FIFO 为空，结束后完整收回三字节 |
| SIGTERM | 四个受控作业达到管道屏障，等待中的第七项未启动，此时终止执行器 | 四项被终止，尾项 skipped，汇总 143，原始三字节完整收回 |
| 没有可领令牌 | 空 FIFO 下顺序执行五项，12 秒以内检出停滞 | 五项全部使用隐式席位，结束后 FIFO 仍空 |
| 输入与配置异常 | 残缺 JSON、空程序名、已关闭的描述符对、缺失 FIFO、普通文件、冲突的本地并发参数 | 六项都以 2 退出。另验证空清单、独立运行和含 shell 元字符的字面参数 |

V0 记录在 `evidence/v0.json`。V1 记录在 `evidence/v1.jsonl`，其中 siblings 保存每次叶进程进出及两组席位事件。私有 FIFO 的初末比较使用字节多重集，允许归还顺序随作业完成次序变化。PID、时钟值和执行顺序随运行而变。

V3 的两种协议复验分别在 `evidence/v3/fifo.jsonl` 和 `evidence/v3/pipe.jsonl`。匿名管道的真实 Make 实验同样测得峰值 3，两条配方共完成 16 项。错误配方验证启动失败和实际退出 23，嵌套执行器验证描述符传递。私有阻塞管道验证执行前、作业运行期间与退出后的 F_GETFL 一致，正常、失败及 SIGTERM 后的异质字节多重集一致。亦复测了高于 1024 的描述符及无法编码的第二行参数。

## 设计依据与参照差距

- GNU Make 定义隐式席位、命名 FIFO 和原字节归还要求。本项目在真正的 GNU Make 实例下验证命名 FIFO 和匿名管道两条路径，单独构造异质字节池检验协议细节。[GNU Make 手册源稿](https://raw.githubusercontent.com/mirror/make/master/doc/make.texi)
- Ninja 自 1.13 起在 POSIX 支持 GNU Make 4.4+ FIFO。本项目执行批处理清单，额外支持继承的匿名管道。Ninja 另提供构建图、增量构建和负载控制。[Ninja 手册](https://ninja-build.org/manual.html)
- Cargo 构建脚本继承一席，额外并行需与 jobserver 协调。两条兄弟配方的验收采用这一调用模型。此项目未实现 Cargo 的构建脚本接口，也未验证 Cargo 或 Ninja 作为父进程。[Cargo 构建脚本](https://doc.rust-lang.org/cargo/reference/build-scripts.html#jobserver)

源码、演示与测试采用 MIT 许可证，见 `LICENSE`。依赖通过系统已有的 Python 和 GNU Make 调用，无内嵌第三方代码。
