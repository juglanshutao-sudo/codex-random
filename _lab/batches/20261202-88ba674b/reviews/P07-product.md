# P07 行星档案字段取样 · 独立产品评审

批次 20261202-88ba674b，create_batch。评审 /root/review_tools，回报 /root，未参与实现。初审提交 `0c22c0acd21f89c7ffe3e4eb2928063cd35783a2`。逐文件校验 Git blob，使用独立临时副本。

```sh
python fieldcut.py inspect fixtures/test_group_fields.xml
python fieldcut.py extract fixtures/test_group_fields.xml --table '#2' --field g1/g1/f2 --records 9:14 --groups 2:8,2:4 --out review-cut
```

交付的 PDS4 标签和数据来自公开 pds4_tools fixture；标签内说明其为功能测试产品。inspect 列出两张表及第一表的计数警告。第二表选中 6 条记录、7 个外层和 3 个内层，共 126 个数。直接按 16800+(记录−1)×880+(外层−1)×88+8+(内层−1)×16+8 计算字节位置，从 DAT 用 struct.unpack_from('>d',...) 解码，对 126 项逐条核对 JSON 的 start、hex、value 和 CSV value，全等。将字段改用重名 PIXEL_CORNER_LON，退出 2 并列出 3 个完整候选路径。把 DAT 截成 35279 字节，读较早的 9:14 条仍退出 2，提示整表至少需要 35280 字节。核对了邻接文件、递归步距、字段编解码、分段输出和失败时未生成所选目录。

**初审建议修订档案身份验证。** 在临时复制的 XML 的 File 下加入 `<md5_checksum>fa8905dea6bf7c1fbcce7f0e415adef9</md5_checksum>`，该值由未改动 DAT 实算。以上命令先生成一份结果，再把 DAT 前 8 个字节逐一异或 255，文件大小和选中记录都不变。此时真实 MD5 为 f72638d857aac454a1a3a15fc36ca240。重新运行仍退出 0，两份 evidence.json 连字节都相同，values.csv 也相同。代码只记录标签摘要和实体大小，研究者无法识别录入了另一个同名等长版本，与留存可重查的原始档案直接相关。

复验要求核对 File 中提供的 MD5/字节长度，明示实际实体摘要，以及对匹配、不匹配和无声明三种情形的行为；拒绝不匹配时不能留下部分导出。本轮独立标量复核覆盖公开测试产品的一张表及指定子区间；未另获真实任务仪器观测或核查完整 PDS4 模式。

## 修订复验

复验提交 `277475a41a49c3867eadaff4eb498e6ae96d8386`，逐项比对源码和交付文件的 Git blob 后，在临时副本设 PYTHONDONTWRITEBYTECODE=1 操作。重复上面 126 个样本的独立定位和 CSV、JSON 校验。先为实体提供正确大小 35280 及上列 MD5，导出成功。使用 hashlib 另算 SHA-256 得 a5268f735c5e3ffd71d15e661e4d4004541d273328aa4806843d5dbf886c393e，与元数据全等。`python -B fieldcut.py verify 标签.xml 结果目录` 输出 Verified 126 samples。只改未抽取的前八字节，extract 退出 2 并指出 declared md5_checksum；复原实体而将 file_size 改为 35279，退出 2 并指出 declared file_size，两次均无半成品目录。

另用原始无 MD5、无 file_size 声明的公开标签导出并成功验证。修改未抽取字节后，verify 退出 2 并指出 evidence.json 与原档回放不同；复原实体、仅给 values.csv 增加一行，退出 2 并点名 values.csv。`python -B fieldcut.py verify fixtures/test_group_fields.xml sample/last-corners` 在干净副本确认正式交付示例的 4 个样本与同一实体。**最终判定：实体身份、抽取数值、归档双文件及原反例通过独立复验。**
