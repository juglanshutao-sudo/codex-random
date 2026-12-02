# P06 额外集成复查

版本 ba226b7790906bff9f2cee5f3ff4ae5b40b40c89。批次主智能体 /root 未编写报价实现。Linux CPython 3.12。运行 python -B -m unittest discover -s tests -q，12项通过。实查 onixcheck 所带 3.1.3.1 reference 和 short 两份 XSD 的 targetNamespace，与代码使用的命名空间一致。

用 examples/winter-offers.xml 作反例，仅把 NotificationType 04 改成 05（删除记录），以 US、2016-01-02 查询。evaluate 仍返回 4 included、1 review、1 个价格冲突，消息输出没有提示删除。接收员若检查含多余内容的撤回记录，可能把已撤回报价列入快照的可用候选。作者应先核对删除通知规则，遇到该类型显示来源并停止生成可选报价或返回明确异常；核对正常未提供报价的删除记录也保留可解释通知。另请实测报价条件是否足以认定同口径异价，以及人工复核结果能否定位到限制来源。
