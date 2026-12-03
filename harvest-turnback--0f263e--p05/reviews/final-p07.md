# P05 独立终验

**最终结论：V4 通过。** 冻结版本 41a396966a8e4767074de238a0678962b852d5ee 已通过真实 Zenodo 两次接续、错误上游不发布、原始文件保护和 36 项回归。下方保留触发返修的 V3 原始证据。

评审人 /root/p07。2026-12-03 UTC。V3 冻结版本 b08e6de37516dc1474969742df7a06cf7326444f。核对 evidence/v3-source.sha256 的七个文件，30 项回归通过。

## V1 问题逐项重放

运行 `python -B reviews/utility_probe.py`。客户端发现令牌到期后，续记其建议的初页现被接受为第二次尝试，仍保留旧水位。第一批在截止日内的窗口于次日重开，完成后推进至 2026-09-04。maps 查询收到 maps-other 记录被拒绝，退出 2；输出硬链接指向原 XML 也退出 2，原内容逐字节保留。真实 Zenodo 单秒记录、重复页和含 4 个版本、1 组冲突的普通收割仍可重放。

## 真实交接包和下一条请求

在全新临时目录解开 demo/zenodo/advanced-recovery.zip，将 turnback 按包内时钟运行。生成的报告和原 receipt.json 字节一致；包内记录 oai:zenodo.org:14431543 已跨两个窗口，水位止于 2024-12-13T02:04:55Z。

```sh
python -m zipfile -e demo/zenodo/advanced-recovery.zip advanced
python -B turnback.py advanced/journal.json --as-of 2026-12-03T14:39:08Z --out recomputed.json
cmp recomputed.json advanced/receipt.json
python -B recover.py advanced/journal.json --next-until 2024-12-13T02:04:56Z --out next.zip
```

**V3 尚未通过。** 最后这条实际 GET 返回 HTTP 422，线上入口退出 2 并留下空的目标位置。单独读取响应体可见合法 OAI noRecordsMatch 信封。对同一条实际 URL，保存回复后经离线导入，程序正确生成第 3 窗的回执，将水位推进至 02:04:56Z、保留 1 个独特版本。对照 GET 表明 54–55 秒有记录返回 HTTP 200，55–56 秒与 55–59 秒两个空窗都返回 422。问题定位至接收非 2xx HTTP 响应体阶段。声明的真实单步联网与跨包续采流程受影响。

[留存的完整 411 字节 XML](zenodo-20241213-020455-020456-422.xml) 的服务器时间为 2026-12-03T14:42:41Z，SHA-256 为 ba488be2e468c5015652dd00dbd5aa145227b5cc869775f173e618a217c623a7。仅含协议端点、时间与空窗错误，无个人信息。网络服务重新请求时 responseDate 会改变。[对应 Zenodo 查询](https://zenodo.org/oai2d?verb=ListRecords&metadataPrefix=oai_dc&from=2024-12-13T02%3A04%3A55Z&until=2024-12-13T02%3A04%3A56Z)

```sh
python -B recover.py advanced/journal.json --next-until 2024-12-13T02:04:56Z --request-url 'https://zenodo.org/oai2d?verb=ListRecords&metadataPrefix=oai_dc&from=2024-12-13T02%3A04%3A55Z&until=2024-12-13T02%3A04%3A56Z' --reply reviews/zenodo-20241213-020455-020456-422.xml --out offline.zip
```

修复门槛为线上同一空窗成功发布、原始 XML 可重审，同时维持对非协议 HTTP 错误的拒绝。实际检查限于此公共端点和已封存的受控故障样例。

## V4 最终判定 · 通过

2026-12-03 14:46 UTC。按指定冻结版本 41a396966a8e4767074de238a0678962b852d5ee 的 evidence/v4-source.sha256 对照八个文件；全部哈希相符。实际复跑 V1 的独立探针和 36 项单元/集成检查。由上一版本冻结的 advanced-recovery.zip 在临时目录重新开始，两次联网恢复均独立从 Zenodo 取得 HTTP 422，并解析出有效空窗。首次生成的 ZIP 解包后直接成为第二个 GET 的起点。

|实测步骤|结果|
|---|---|
|55→56 秒（第 3 窗）|HTTP 422，noRecordsMatch，水位进至 02:04:56Z，唯一版本 1。|
|56→57 秒（第 4 窗）|HTTP 422，noRecordsMatch，水位进至 02:04:57Z。原有记录 oai:zenodo.org:14431543 的两个来源仍可追溯。|
|原件与重放|两条真实请求在同一服务器秒 14:46:51 收到内容相同的空窗信封，SHA-256 均为 2e52c22869a508fcdf98f1d173afeefe8c2a0641759b196cd39cdf424179ac0d。不同 URL 均记账，四个唯一 XML 文件均能由内容重算其文件名。第四窗整份回执与独立 CLI 在记录时钟的离线重算字节相同。|
|独立本地 HTTP 服务负例|分别送出 HTTP 422 HTML、HTTP 503 携带合法空窗 XML、HTTP 422 携带另一仓库的 XML。三次均退出 2、无输出包、输入字节保持一致。用本仓库合法 422 XML 作阳性对照，退出 0 并发布包。|

```sh
sha256sum -c evidence/v4-source.sha256
python -B -m unittest -q
python -B reviews/utility_probe.py
python -B reviews/final_transport_p07.py
python -m zipfile -e demo/zenodo/advanced-recovery.zip advanced
python -B recover.py advanced/journal.json --next-until 2024-12-13T02:04:56Z --out third.zip
python -m zipfile -e third.zip third
python -B recover.py third/journal.json --next-until 2024-12-13T02:04:57Z --out fourth.zip
python -m zipfile -e fourth.zip fourth
python -B turnback.py fourth/journal.json --as-of 2026-12-03T14:46:51Z --out recomputed-fourth.json
cmp recomputed-fourth.json fourth/receipt.json
```

重做在线部分时应取新第四个包 receipt.json 的 as_of；这里给出本次实际时钟。本结果覆盖有界秒级的真实空窗恢复和受控错误，依赖服务端对数据、删除策略和时间范围的真实声明。跨仓库、长期迟报、超大规模收割和部署可用性未作评估。
