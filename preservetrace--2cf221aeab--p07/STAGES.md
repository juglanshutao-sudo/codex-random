# 研发与验证记录

**V0** 实测同值异域与重名案例，以分域索引替代首个字符串命中。执行 python3 evidence/probe.py 得到 local/7 唯一 B，加入同域实体 C 后得到两个候选。[探查输出](evidence/probe.json)。待解决跨文件与反向引用。

**V1** 实现原生和 METS 内嵌 PREMIS 的解析、别名索引、唯一/悬空/歧义解析、双向有界遍历、代理叶子、JSON/CSV 导出、strict 批处理模式。钢化输入包括拒绝 DTD、无效 XML、未支持根和重复文件。verify.sh 从公开 CLI 以 CSV 读者独立复读，已运行通过。[输出](evidence/check-v1.txt)。真实 LOC 样例含十一实体，成功解析三条引用；原网址和校验值在 evidence/loc-sample.json。另核实真实 METSRW 生产样例使用 PREMIS 2.2，不能代表已通过 3.0。仍有重要差距：对多代迁移，双向邻域并不直接给出可证明的上游路径；对未知角色须维持保守。

**V2** 独立评审 /root/release_a 在 3f6c4aae9d02b6257ab6d550ab953c30ba2f7c78 发现 A1。用未知 X-NONSENSE 声明复现了 Python LookupError。现从 XML 解析点转换成带输入文件位置的错误；在公开 CLI 分别测未知编码及不支持的多字节编码，退出 2、stdout 为空、stderr 指出文件及编码且无调用栈。由原评审独立复验后方能关闭。

**V3** 原先须查看完整邻域并人工判断代际方向。现用事件 linkingObjectRole 的 source/outcome 为对象建立双向可选的有向遍历：从结果追源、从源追结果，按引用数限制深度。多源分叉保持原始声明证据，未知角色和不确定身份均不扩展。添加第二代复制件及导出；从 access-jpeg 回溯两代得 5 节点/4 声明，反向查询同集且距离互补。循环输入在 999 跳预算下仍止于 2 节点，未知角色止于 2 节点。跑 `./verify.sh` 检查原有行为及 JSON/CSV 实际导出。[验收输出](evidence/check-v3.txt) · [上游证据](evidence/upstream.json)。当前不做机构自定义角色映射、METS 隐含关联或事件成功断言。