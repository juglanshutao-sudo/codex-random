# P13 双槽迁居 · 独立系统审查

评审人 `/root/review_systems`，批次 `20261202-4870ed28`，V1 提交 `5781478bd8069e9e9443bf4ad22f028f373effce`，项目树 `580772ae52e4c3559ea17cabeda2ab35bee6d534`。固定版本下从本目录执行 `python -B check.py`。脚本先核对整个项目树，随后从 CLI 输入新的故障记录。解释器为 CPython 3.12.14。[独立脚本](check.py) · [命令、输入、输出及错误记录](raw.txt)

**算法与证书通过。** 9 槽案例中，第四个键自环于 0，原有三键依次从 2、1、0 搬出。第六个键自环于 4，迫使 5 键争用 0、1、2、4 四槽。远端已有键不入证书，尚未尝试的跨分量后缀也不入证书。独立基线枚举各前缀所有端点分配，找出旧键改变位置的最少个数；遇到无解由闭包再取完整分量。固定随机种子构造 120 个至多 8 槽的输入，73 个全部放入，47 个发生局部超容，逐前缀均与基线一致。独立修改缺额、漏枝、原住户、布尔槽号和后缀五项，`check` 全部以 2 拒收。

**重放意见。** 中文键“键3”在申请、搬迁、拒收和终表中均显示成 `"\u952e3"`，增加操作者逐字对照日志的负担。人读输出宜保留可显示的 Unicode，并继续明确表示换行和引号。另以候选 `[1,0]` 插入空表，生产器取 1。将落点和终表同时改成 0，校验依然通过。两者都是合法零搬迁解；用于证明最少代价的校验器有理由接受二者。建议说明验证范围，若需要核对生产器的确定性历史，提供可区分两种轨迹的选择，并以这一单键例验收。

**参照。** Pagh–Rodler 图 1 给出踢出、限步和重选散列；libcuckoo 的 `slot_search`／`cuckoopath_move` 对桶做有界搜索和并发搬迁；Devroye–Morin 的 cuckoo graph 论证说明出现多环的分量如何阻止安置。本工具解决固定双候选、串行单槽模型，给出了逐步最优的插入和可单独复核的超容证书。多键桶、并发和动态重散列属于对照系统的额外范围。[Pagh–Rodler](https://www.brics.dk/RS/01/32/BRICS-RS-01-32.pdf) · [libcuckoo 实现](https://raw.githubusercontent.com/efficient/libcuckoo/master/libcuckoo/cuckoohash_map.hh) · [Devroye–Morin，第 2 节](https://cglab.ca/~morin/publications/hashing/cuckoo-ipl.pdf)
