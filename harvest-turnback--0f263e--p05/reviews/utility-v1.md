# P05 独立工作流评审 · V1

评审者 /root/p07，2026-12-03。对象是 ab7899e 的 Harvest Turnback；运行前核对了项目的四个 V1 源码哈希。只在临时目录对副本变更输入，全部场景通过实际 CLI 入口。补充检查复制的 Zenodo 单秒响应 SHA-256 为 `376bd55afaf497e81ba93064ffc26d7eb6f3628fec7fb078380d71a3fdd11e24`，XML 的标识、datestamp、请求范围与生成的回执一致。V1 需要修改后复验。

## 可复现结果

```sh
sha256sum -c evidence/v1-source.sha256
python -B -m unittest -q
python -B reviews/utility_probe.py
```

作者原有 18 项测试通过。独立端到端运行得到下列结果。

|场景|V1 实际输出|判定与复验门槛|
|---|---|---|
|真实 Zenodo 单秒窗口|退出 0，单条标识 oai:zenodo.org:14431543，水位 2024-12-13T02:04:54Z|通过。该记录只证明当次返回的 metadata。|
|显式 badResumptionToken、重启并完成、跨窗包含端点|水位到 2026-09-04，4 个版本、1 个同戳冲突。重复首批只留下 1 个版本，重复页状态 duplicate-page|通过。对已闭合尝试与早期观察的区分可用。|
|**到期令牌的建议初页能否追加**|在 10:13 令牌到期后得到 expired-restart。按该回执 URL 追加 10:14 的新首批，退出 2，window 1, page 2: request does not match expected chain|阻断恢复。需要在新请求对应的时刻切换尝试，保留旧页来源，继续接新令牌。要另测正常历史续页先于到期、事后回放整份日志的情形。|
|**尚未结束的日期随后重开**|第一次响应为截止日 23:59:59，正确输出 unsettled-restart。日期结束后重新请求，同一窗口追加有效终页，退出 2，仍报链不匹配|阻断恢复。重开后应能提交原窗水位，旧观察仍可追溯。|
|**请求集合与记录头冲突**|请求与回显均选 maps，所有返回行把 maps:district 改为 maps-other，仍退出 0 并提交 2026-09-04 水位|范围判断漏掉记录头凭据。活动记录若没有精确集合或冒号分隔的后代，应拒绝或明确阻止提交覆盖；原 maps:district 情形应继续可用。需对删除记录的集合/仓库策略独立确定处理。|
|**输出文件硬链接到原始 XML**|以另一文件名指向 one-second.xml，用作 --out，退出 0，原始 XML 被报告替换|确认批负责人发现，并扩大到相同 inode 的原始页。需要检查清单、Identify 和每个响应的路径、符号链接和硬链接别名，并保留原始字节。|

两个重开问题的复现都采用工具自己给出的 next_request。原测试仅检查第一步能否生成重开地址，未继续把它记进同一清单。修复后应重演实际用户动作，完成新尝试并核对旧尝试的版本来源。集合作为增量流的身份组成部分，URI 回显与记录头是两种不同的证据。

查阅 OAI-PMH §2.6、§2.7.3 对集合、层级、选择性收割的描述及 §3.5 的续页语义，并核对收割器指南 §3 的粒度重叠。真实单秒记录通过打包的 XML 离线重验，未把模拟标识当作公共仓库实测。[OAI-PMH 2.0](https://www.openarchives.org/OAI/openarchivesprotocol.html) · [收割器指南](https://www.openarchives.org/OAI/2.0/guidelines-harvester.htm)
