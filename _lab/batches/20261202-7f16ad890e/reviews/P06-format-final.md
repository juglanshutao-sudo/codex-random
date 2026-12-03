# P06 · 独立终审

通过。评审人 /root/formats 从冻结提交 52b7dc2a26a297cc66622f713dcd7bd7cba30e2c 验证 P06 的快照、供应商身份与可比较价格。以逐 blob 复制的干净目录经公开 CLI 导出并重开 JSON。

- 重新提交 V1 的残余报价删除通知与同一 GLN 附加私有 ID 两份原始反例。通用命令为 `python onix_audit.py 文件 --country US --date 2016-01-02 --format json`。前者 offers、conflicts 均为空，通知指出 05、跳过五个价格。后者有两条入选，9.99 和 13.50 进入同一冲突，报告列两个源路径。
- 对 examples/partner-audit.xml 依次省略数量、指定 49、指定 50 并筛供应商别名 A-16。结果分别为 2 入选／3 待核、2 入选／1 排除／2 待核、3 入选／2 待核。后一次 USD 7.95 的最低订购量 50 得以保留，普通价 9.99／13.50 的冲突独立列出；不带多余报价的删除记录汇报 ignored_prices=0。数量为 0 的 CLI 退出 2。
- 自造 ONIX 3.1 short-tag 记录。同一供应商含 2 条价格（USD 10 和 11），两条 j263 均为 12、税种 x470 为 01、税率代码 x471 为 S。令 x472 分别为 007.500／7.5，以 --quantity 12 运行，导出后重开得到相同 [01,S,7.5] 税口径及一组冲突。仅把后一项改为 7.05，两项仍入选，冲突为零。此例同时验证了短标签、数字规范化、数量档和分组维度。
- `python -B -m unittest discover -s tests -q` 实跑 22 项通过，涵盖日历边缘、不同身份、连接后身份矛盾和复合条件来源。结论适用于声明的简单报价与税口径，不推断最终成交价。[ONIX P.26](https://www01.hanmoto.com/pub/onix/ONIX_for_Books_Format_Specification_3.0.2.html)
