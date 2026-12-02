# P07 使用与源码审查
/root 未参与本项目实现。Git a78be0b6f807ffa3dd28c44e123a2bdb95843d57，项目树 21de45eeeddd6cd940094b474d3a57fd8dfc8eb5。Python 3.12.14 Linux。另行解包运行 8 项回归均通过。阅读分组与按类型标识连接的实现、隔离多候选的规则和输入解析。七集迁移案例覆盖已更换 GUID、无法配对、同源媒体地址冲突，JSON 可回读。

自制两份相同单集 RSS，无 GUID，唯一标识为 `<enclosure url="https://radio.example:wrong/1.mp3"/>`。用 CLI 的 --check --json 比对，返回 0，将不可用的端口作为可靠身份归入 unchanged。V2 请核验端口数字和范围，对未形成可用地址的记录保留 review 及原始值，并验证不误伤 IPv6 或显式合法端口。建议 V3 区分缺 GUID、缺媒体与资料字段差异，供迁移人员核对单一身份证据。复验待进行。

最终复验 8b0402bf，树 472550e2。干净副本 15 项回归全部通过。独立输入两份同 GUID 的相同 feed：URL 端口为 wrong 时返回 1，status=review，保留 invalid-enclosure、逐项缺失字段及 GUID 证据；合法 IPv6 地址 http://[::1]:8420/1.mp3 时返回 0，match_basis=guid+enclosure。关闭无效地址误识别，并通过新增决策依据检查。
