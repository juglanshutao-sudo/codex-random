# 语料卡

发布方为美国政府出版局 GovInfo，内容由美国国家档案与文件管理局制定。取 2024 年 36 CFR 第 3 卷，2026-12-01 实际下载并阅读了下列三个原始 XML。训练和留出文件的每行带有条节及按 XML 中 P 元素从 1 起计算的位置。附录、图片、联系人信息和被引用的外部技术标准全文均未收录。

| 分类 | 文字出处 | 训练 / 留出 |
| --- | --- | ---: |
| disposition | [Part 1226, Implementing Disposition](https://www.govinfo.gov/content/pkg/CFR-2024-title36-vol3/xml/CFR-2024-title36-vol3-part1226.xml) | 23 / 11 |
| facilities | [Part 1234, Facility Standards for Records Storage Facilities](https://www.govinfo.gov/content/pkg/CFR-2024-title36-vol3/xml/CFR-2024-title36-vol3-part1234.xml) | 29 / 16 |
| digitization | [Part 1236, Electronic Records Management，仅数字化条节](https://www.govinfo.gov/content/pkg/CFR-2024-title36-vol3/xml/CFR-2024-title36-vol3-part1236.xml) | 57 / 15 |

这些美国联邦机构撰写的法规文字在美国属公有领域，依据 17 U.S.C. §105。GovInfo 对政府出版物中另行授权的第三方材料作了区分，本语料只选法规正文的机构撰写段落。版权标示仅涉及所附文字，引用技术标准名称不会授予该标准全文的复制权。[GovInfo 官方政策](https://www.govinfo.gov/about/policies)

数据表示档案业务问题，不包含提交者个人档案或真实用户工单。部分文字依赖前后文。分类标签从规章所处条节获得，属于弱标注。挑选时覆盖了有直接主题词的段落以及只提供程序、条件或上下文的段落。测试组按条节预分配：处置 1226.16/.20/.22；库房 1234.20/.24/.32；数字化 1236.41/.52。其余所选条节用于训练。去除段首枚举符和多余空白，保留正文和段内法规引用；分词器忽略数字。不能据此判定某项实际处置是否合法。

六条 `examples/inbox.jsonl` 及单独的 `examples/feedback-probe.jsonl` 为本项目原创的虚构工单，所附代码、标签、示例文本和抽取脚本使用根目录项目内的 MIT 许可证。未调用外部推理服务。

## 从官方文件复现

在项目根目录执行。网络只用于重新获取原文；使用内置语料运行完整应用不需下载。脚本校验每个原始 XML 的固定 SHA-256，并按显式条节和段落选择表生成两个 JSONL。

```sh
mkdir -p original
for part in 1226 1234 1236; do
  curl --fail --location "https://www.govinfo.gov/content/pkg/CFR-2024-title36-vol3/xml/CFR-2024-title36-vol3-part${part}.xml" --output "original/part${part}.xml"
done
python tools/extract.py original rebuilt
cmp data/train.jsonl rebuilt/train.jsonl
cmp data/holdout.jsonl rebuilt/holdout.jsonl
```
