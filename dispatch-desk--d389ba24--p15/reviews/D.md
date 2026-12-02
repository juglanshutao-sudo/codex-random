# P15 独立评审 D

评审人 /root/review_d。固定提交 7cab5bafa39a0443af54bc96d6bd5c41075d803e，此项目和 cfa50ac2b7665fd635ee4c14fa4ee4ebab7f3277 内容一致。固定快照在 Linux x86_64、Python 3.12.14 实测。数据采用项目内分割的 Banking77 四类，声明的固定上游提交为 57ec275d8078af65b7731c2a98be812d844a6d6b。

## 全流程实测

从项目目录运行，输出文件位于临时目录，下例省略其路径。

```sh
python -B -m unittest -v
python desk.py train data/train.jsonl model.json
python desk.py predict model.json data/inbox.jsonl queue.jsonl
python desk.py evaluate model.json data/test.jsonl eval.json
python desk.py correct model.json data/review.jsonl revised.json
python desk.py predict revised.json data/inbox.jsonl revised.jsonl
```

五项测试全部通过。模型重开得到 677 行，版本号以 b80139d8 开头。四类留出数据各 40 条，重复剔除 0 条。159/160 的第一候选与答案相符，151 条自动路由全部命中。独立解析输出，核对 eval.json 和两版来函预测，三个结构化结果均与仓内 evidence 下的对应记录相等。四封来函的分差减先验、减全部词贡献后，最大绝对残差小于 5e-15。第四封从 review 改为 cash_withdrawal_charge / route，订正后模型为 678 行，新版以 41fbddaf 开头。第二封语义是取款收费，旧版与新版均错分而自动接受，README 已准确披露。

将订正记录的 reviewed_revision 改为 stale，退出 2，已有输出逐字节保全。阅读 desk.py 的切词、预测阈值、证据编号、规范化重叠排除、快照指纹和原子写入。可追溯建议、边界送审、同版本订正可实际操作。README 所列 Paperless-ngx、scikit-learn、Label Studio 分别对应工作流、计数模型和人工确认，Banking77 另有署名及分割来源。本复验没有部署对照系统。

## V1 待修正

将模型文件内容写成四字节 JSON `null`，运行 `python desk.py predict badmodel.json data/inbox.jsonl existing.jsonl`，进程退出 1，打印完整 traceback，末行为 `AttributeError: 'NoneType' object has no attribute 'pop'`。原输出字节保全。load_model 在验证类型前直接 pop。建议在取字段前验证模型根对象和必需结构，给清楚的模型错误及项目常用失败退出码 2。V1 等待修正后独立复验。
