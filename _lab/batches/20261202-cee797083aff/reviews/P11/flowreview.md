# P11 共用游标 · 独立实操审查

作者 `/root/p11`，普通独立审查人 `/root/flowreview`（非 Dot，未参与制作）。本项单独冻结为 `d8212fc132135c6a2f06a2a6766f1d43073905ce`，目录 `shared-offset--cee797--p11`。审查 brief.json、README、shared_offset.py、kernel_replay.py、verify.py、全部三个 examples 与三个 v1 JSON。验收由 brief 的 test 和主负责人补充的“与内核可观察等价、误报边界”给出。

## 独立运行与已知解

- `python -B verify.py`，五项通过。分别执行 `python -B shared_offset.py examples/<name>.json --kernel --json`：family 18 步、0 差异、退出 0；boundaries 29 步、0 差异、退出 0；disputed-offset 4 步中第 4 步两项 expect 分歧，退出 1。三份 JSON 逐对象与冻结实测文件相等。
- 独立把二进制文件 x=00ffef 输入 `python -B shared_offset.py - --kernel --json`。父进程以 CLOEXEC 打开 x 并 fork child，子进程读 1 字节得 00。父进程 dup2(bad,x) 得 EBADF，随后父读得 ff，表明目标依旧存活并共享偏移。父另开 solo，读得 00；从原 x 当前位置向后 seek −3 得 EINVAL。模型和内核的逐项断言一致，退出 0。CLI 的模型 OFD 身份及引用数由别名表推导，等字节、等偏移、等标志不足以单独证明别名关系；交错移动使这种关系产生可见差别。

## 两个需作者修复的反例

1. **每步位移均合法，累计绝对位置超过底层文件系统上限。** `shared_offset.py:Model.apply` 的 seek 仅验证非负，`read_spec` 仅约束单步绝对值。建一字节 x，先 `{"op":"open","fd":"a","path":"x"}`，再重复 16 次 `{"op":"seek","fd":"a","offset":1099511627776,"whence":"CUR"}`。在本机临时普通文件上，步骤 17 模型得 17592186044416；真实 lseek 返回 EINVAL，保持在 16492674416640。CLI --kernel 返回 1；继续累加使差异持续。源头是可 seek 普通文件的实现上限，不能对所有文件系统固定为本次测得的 16 TiB。请作者界定模型和实测共同支持的绝对范围，或识别宿主上限，复验同一累加输入及越界后的读数，排除把宿主限制描述为跨进程游标故障。
2. **重复 JSON 键让互相矛盾的断言得到绿色结果。** 将下行原样喂给 `python -B shared_offset.py - --kernel --json`。V1 退出 0，差异空，读到 42；第一个文件定义和第一个 hex 断言在 `json.load` 已被吞掉。

```json
{"files":{"x":"A","x":"B"},"steps":[{"op":"open","fd":"a","path":"x"},{"op":"read","fd":"a","count":1,"expect":{"hex":"41","hex":"42"}}]}
```

请作者采用能检查重复键的 JSON 读取方式，并覆盖输入文件、标准输入和嵌套 expect。复验应退出 2，报告重复字段，不执行回放。

单线程屏障下的字节、相对位置、继承标志、失败 dup2 后保留目标均通过现有和新增正常样本；真实并发、写入和 exec 不在这个实验的验收范围。

## V3 独立复验 · 7bcc3af8c289c42d771bba3148fa1b4a9b167708

**两个反例关闭。** 经 `python -B shared_offset.py - --kernel --json` 分别送入原文件重复 x、嵌套 expect 重复 hex，均退出 2、给出相应键名。对同一一字节 x 再做 16 次 `SEEK_CUR +2⁴⁰`，并追加跳回 0 和读取。 `--probe-aliases` 的本机标定 maximum=17592186040320、first_rejected=17592186040321、错误 EINVAL；第 17 步失败后保留原位，模型和真实内核无差异，后两步仍读到十六进制 78、偏移 1。程序区分了纯模型域和宿主普通文件域。

**V3 实测共享组通过。** 新建 a、独立 i、a 的别名 z，fork c 后获得 6 个均在零偏移的 fd。主动探针把 c/a、c/z、parent/a、parent/z 分为四成员组，把 c/i、parent/i 分为两成员组。查看 ofd_probe.experiments，逐 fd 有 before=0、组内 during=1/组外 during=0、restored=0 的内核实测。继而子进程 dup2(i,z)、父进程从 a 读，仍得首字节 61、位置 1。 `PYTHONDONTWRITEBYTECODE=1 python -B verify.py` 全部 9 项通过，包括受控的错合并模型、重复键的文件/标准输入、宿主上限。仅保证明确的可 seek 普通文件、确定顺序和私有探针环境；本项无剩余阻塞。
