# P05 独立终验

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
