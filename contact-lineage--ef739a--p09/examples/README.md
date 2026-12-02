# 样本来源

| 文件 | 来源与预期 |
| --- | --- |
| rfc-left.vcf、rfc-right.vcf | 使用 RFC 6350 §7.1.3 的 EMAIL、PID 和两个源映射数值。同一邮件从 jdoe 改为 john，唯一公共身份为来源 3eef… 的本地号 5。原文是两个片段；这里各补同一个 UID 和 FN，使它们成为可按联系人关联的完整样本。 [RFC 6350 §7.1.3](https://datatracker.ietf.org/doc/html/rfc6350#section-7.1.3) |
| sync-left.vcf、sync-right.vcf | 自编设备迁移样本。来源序号和 URI 拼写均改变，邮箱地址修改，电话保持相同，另有未声明来源的属性和仅带本地 PID 的属性。 |
| collision.vcf | 自编损坏快照，同一全局属性身份被同侧两个 EMAIL 占用。 |
| sabre-converter.vcf | sabre/vobject 的 testPhoneNumberValueTypeGetsRemoved 测试中预期输出。其无显式 VALUE=text 的 UID 为 foo，本工具在严格 URI 关联模式下退出 2。该库测试的是 TEL 格式转换，文件说明两个工具在 UID 接受范围上的差异。[上游测试](https://github.com/sabre-io/vobject/blob/master/tests/VObject/VCardConverterTest.php) · [BSD 许可证](https://github.com/sabre-io/vobject/blob/master/LICENSE) |

除所引 RFC 与 sabre 测试数据外，其他身份与地址均为演示用途。
