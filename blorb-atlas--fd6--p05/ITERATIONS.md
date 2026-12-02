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
