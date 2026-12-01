# 分枝数组档案

给一组固定位置的整数建立版本。两人可以从同一个版本各改几个位置，查看哪些位置能自动合并、哪些需要裁决，再保留两条父边生成新版本。可用它检查持久化树里哪些子树可以整段跳过。

## 运行排班示例

Python 3.10+，需要标准库 sqlite3。开发验证环境为 CPython 3.12.14。进入本目录运行：

```sh
python3 -B demo.py
```

演示从零建立八个时段的排班表。下标 1、2 都被改出两个不同值，所以预览返回一个区间 `[1,3)`，列出原值 `[2,2]`、前台方案 `[5,5]` 和现场方案 `[4,6]`。下标 6 被两人改成相同的 4，会自动保留。一次缺少裁决的提交返回状态 3，然后演示在下标 1 选 5、下标 2 选 6，产生最终数组 `[2,5,6,7,1,2,4,8]`。

## 用自己的数据

以下例子从新文件开始，数据库会跨进程保留版本。版本名在同一档案中唯一。空修改可以命名一个共享原根的新分支。

```sh
python3 -B branch_array.py apply my.db '{"op":"init","id":"base","values":[20,20,20]}'
python3 -B branch_array.py apply my.db '{"op":"edit","id":"left","parent":"base","changes":[[0,21],[2,25]]}'
python3 -B branch_array.py apply my.db '{"op":"edit","id":"right","parent":"base","changes":[[0,23],[1,19]]}'
python3 -B branch_array.py bases my.db left right
python3 -B branch_array.py preview my.db base left right
python3 -B branch_array.py apply my.db '{"op":"merge","id":"joined","base":"base","left":"left","right":"right","resolve":[[0,22]]}'
python3 -B branch_array.py show my.db joined
python3 -B branch_array.py graph my.db
python3 -B branch_array.py export my.db > journal.json
python3 -B branch_array.py import reopened.db journal.json
```

`joined` 的值是 `[22,19,25]`。也可用 `python3 -B branch_array.py import demo.db examples/roster.json` 一次导入完整演示。import 可从 `-` 读取标准输入，并把整批事件追加给现有档案。任一事件失败则整批回滚。并行写入由 SQLite 事务串行化，等待上限 15 秒。输出为 JSON；输入无效或数据库错误返回 2，缺少冲突裁决返回 3。空历史尚无可以导出的初始化事件。

## 语义与成本

- 单边改变保留改变，两边同值保留该值，两边相异且均异于基准产生冲突。一次合并必须恰好为所有冲突下标提供整数。裁决可以取任一整数。冲突区间右端不含，按下标递增。
- `bases` 列出双方的所有最佳共同祖先。双亲历史可能产生多个最佳者，此时在 `preview` 或 merge 的 `base` 指定你要采用的候选。不同基准可能改变合并结果。传入更早但已被共同后继覆盖的祖先会报错。
- 不可变二叉树在点更新时最多复制从根到该叶的一条路径，时间与新增节点都是 O(log n)（单元素为常数）。整形数组可为空。多点提交逐项应用，同一提交中重复下标会报错。结构共享以对象身份判断，独立改回相同值仍会按值核对。
- 合并树遍历最坏 O(n)，冲突裁决另外需要 O(k log n) 才能写入 k 个槽位。基准验证遍历可达父图。每次 CLI 使用当前日志重建历史，整个日志必须适合内存。操作计数只测合并树。该格式保存操作、父边和裁决，未包含压缩快照、插入/删除或远程协作。

## 复现与来源

```sh
python3 -B probe.py
python3 -B -m unittest -v
python3 -B demo.py
```

[立项假设与三份实际查阅的参照](docs/design.md) · [实验原始数据](evidence/v0.jsonl) · [逐命令演示记录](evidence/demo.jsonl) · [测试输出](evidence/tests.txt) · [轮次记录](docs/rounds.md)。样例、源码、日志均为原创。本项目采用 [MIT 许可证](LICENSE)。
