# 实现和证据

## V0 · 手算偏移验证 · 2026-12-02

**实质迭代。** 首先用[独立探针](evidence/v0_probe.py)写出小包，包含奇数长度注解、用作定位标记的 ZCOD、共享 Rect 的两行索引，以及单独的 PNG 封面。执行 `python3 evidence/v0_probe.py`，首五个块头分别为 12、72、82、94、110。字节 80 是载荷，81 是填充，82 已经是下一个块。它验证了先扫物理块再查逻辑行的方法能处理别名。这里的 ZCOD 只用于验证地址；发行样本需要另外制作可运行的游戏。[原始输出](evidence/v0.txt)

## V1 · 完整回执与真实发行包 · 2026-12-02

**实质迭代。** 实现只读目录、单键查询、封面跳转、范围诊断和机器接口，原创可运行的二择 Z-machine 短篇、PNG 封面和 AIFF 铃声。用生成器把 6 个资源键装入 8 个物理块，在另一份包中把索引字段从块头移到 AIFF 载荷。正常回执报告 1552，错误回执将 1560 定位到载荷并指出索引字段 80。先用 Frotz 播放时发现故事缺少声音能力标记，补入请求标记和能力检查后，在文本解释器上两个结局都正常完成。[好包](evidence/catalog.txt) · [错误回执](evidence/misbound.json) · [敲钟分支](evidence/frotz-ring.txt) · [等待分支](evidence/frotz-wait.txt)

**核对。** 执行环境 Debian 13，CPython 3.12.14。维护者 blorbtool 的 `list` 与 `index` 实际读取本包，其 8 个块头和 6 个资源记录与 Atlas 一致。Frotz 2.55 使用 Debian 的 `frotz_2.55+dfsg-2_amd64.deb` 中的 dfrotz。二者均仅作为外部对照工具使用。本文档中的验证是项目负责人自测。[blorbtool 物理表](evidence/blorbtool-list.txt) · [blorbtool 索引](evidence/blorbtool-index.txt)

```sh
python3 blorbtool.py examples/tide-bell.zblorb list
python3 blorbtool.py examples/tide-bell.zblorb index
printf 's\n' | dfrotz -p examples/tide-bell.zblorb
printf 'w\n' | dfrotz -p examples/tide-bell.zblorb
python3 -m unittest -v
```

本地验收覆盖共享起点、未知类型、提供多个候选的冲突索引、封面遗失、Rect 封面、坏索引计数、所有小包截断点、全部偏移分类、CLI 返回码与可重复生成。十个测试方法通过。[原始测试](evidence/v1-tests.txt)

**参照与可继续缩小的差距。** Blorb 2.0.5 定义合法的非唯一物理目标、四字节类型及 Fspc 的二级引用；其 §8 排除 Rect 封面，因此示例专门用一张可解码 PNG 作封面。维护者 blorbtool 还能把 AIFF 连同 FORM 头一起导出。Atlas V1 的区间描述使用户可以定位铃声，尚未直接生成独立媒体文件。Glk 的加载语义使 `Snd 3` 的目标比“第五个块”更适合运行时问题定位；本工具报告寻址结果，真实声音输出仍取决于解释器。[Blorb 2.0.5](https://eblong.com/zarf/blorb/Blorb-Spec.html) · [blorbtool 源码](https://eblong.com/zarf/blorb/blorbtool.py) · [Glk 的 Blorb 接口](https://github.com/iftechfoundation/ifarchive-if-specs/blob/main/Glk-Spec.md)

**溯源。** 两份 7258 字节的 .zblorb 均自产；正常包 SHA-256 为 `3a85454b648fe8e604711489efcac74cb1aba696a1250b7519bd096cb4d7a17c`，损坏包为 `516f8952cc5fbe6b9ea3a319583484a68f8e2c0b16503eee3de82f7f3ad9b9dd`。对照用的 blorbtool.py 哈希为 `9ebc588b5606f8db33da549d0764c8322bc56f321a7da6a15d54d18c58ce1850`，Debian Frotz 包为 `1002bcea08bd8ada9cbc6c9df4941dc6499f5c13668342809c239b5a1fc996dc`。[Frotz 软件包](https://deb.debian.org/debian/pool/main/f/frotz/)

## V2 · 修复可执行包的启动键检查 · 2026-12-02

**实质迭代。** 独立工具评审在冻结版本 `f952d5c` 将发行样本字节 28–31（原 Exec 0 的编号）改成 1，发现目录结果仍成功。此时故事字节可以定位，但解释器查找默认程序时会失败。负责人复现该问题，先加入测试观察到预期 1、实得 0，再对已完成解析的目录检查启动键。Blorb 2.0.5 §5 指定默认程序编号为 0；§5.1 展望的多版本安排也将首选程序放在该键。[规范 §5](https://eblong.com/zarf/blorb/Blorb-Spec.html)

**验证。** `python3 -B -m unittest -v` 的 11 项测试通过。变异样本的目录、Exec 1 和 Exec 0 查询都以 1 退出，错误 `missing_exec_zero` 指向 28；合法的空索引资源包仍通过；包含 Exec 0 的多版本样本可查另一个程序。负责人重跑外部评审脚本，再次验证 6 条物理映射和两条剧情分支。该输出属于修复后的自测，后续独立复验由协调人登记。[测试](evidence/v2-tests.txt) · [复现输出](evidence/v2-boot.txt)

## V3 · 从单键回执直接导出可用资源 · 2026-12-02

**实质迭代。** 为归档员加入 `--lookup … --export NEW_FILE`，把来源区间及 SHA-256 与落盘文件绑定。单个媒体可达数 GB，实际复制按 1 MiB 分块。导出需通过整包预检及所选键的唯一、已知类型解析。AIFF 文件采用整个 FORM，普通块采用除去头及外部填充的载荷。为防目标文件出现不完整内容，先写入同目录临时文件、同步、核对源文件状态，再通过硬链接原子发布到空闲名称。

**与真实工具对照。** `python3 -B evidence/compare_exports.py --blorbtool /path/to/blorbtool.py` 调用原维护者的 `export`：4/4 文件逐字节相同。FFprobe 读取 PNG 为 48×48，AIFF 为 8 kHz 单声道 16 位大端 PCM、0.350000 秒；Z5 为 1168 字节，文本为 31 字节。该脚本在全新临时目录工作，终止后删除副本。[对照脚本](evidence/compare_exports.py) · [精确散列与原始输出](evidence/v3-exports.json)

**边界。** `python3 -B -m unittest -v` 共 16 项通过。覆盖六个键的原始字节、待解释扩展和有损坏包的导出阻断、已有目标和指向输入的符号链接、4 个并发调用只有 1 次成功、模拟磁盘同步故障、2,304,003 字节的奇数长度载荷及复制中输入变化时的清理。原始发行样本哈希与 V1 相同。本次验证在 Debian 本地文件系统运行，其他硬链接文件系统未实测。音频本轮经过格式解码检查，声音实际播放体验仍待听测。[完整测试](evidence/v3-tests.txt)
