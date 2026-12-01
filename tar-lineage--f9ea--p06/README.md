# 叠层文件谱 · Tar Lineage

逐层追溯本地 OCI 镜像归档中的一个路径。比如第二层的缓存列表在第三层消失时，报告会指出替换父目录的文件条目。每个路径保留来源归档、原始成员名、类型和出现层；普通文件另有字节数与 SHA-256。

## 运行示例

在本目录用 Python 3.10+ 执行。样本为三个真实的 gzip 压缩 tar 文件，依文件名按基础层到顶层排序。

```sh
python3 lineage.py list examples/*.tar.gz
python3 lineage.py trace /share/cache/fr/list examples/*.tar.gz
python3 lineage.py trace /etc/app.conf --at 2 --json examples/*.tar.gz
python3 lineage.py list --json examples/*.tar.gz > snapshot.json
python3 -m json.tool snapshot.json
```

第二条会显示第 2 层新增列表，第 3 层的 `share/cache` 文件替换目录，使列表随祖先消失。第三条查询只应用前两层，因此能看到配置被白化，而第三层尚未恢复。对于自己的镜像，按 manifest 中的顺序传入本地解出的 layer blob 路径。命令不会下载镜像或写出文件内容。相同文件名在不同层可重复出现，报告用从 1 起算的层号区分。空根的层号为 0。路径从未出现或已删除，两者均正常返回；查看 history 区分。坏输入返回状态码 2 并解释原因。

## 命名空间规则

- 普通白化文件 `.wh.NAME` 移除下层同名路径及全部后代。不透明标记 `.wh..wh..opq` 只移除宿主目录下的下层条目。两者均在合入本层成员前生效。
- 同名目录合并并更新属性。同名非目录或类型改变造成替换，旧目录后代消失。缺少目录头时通过子条目推导父目录。显式目录可以替换下层同名叶节点；在下层叶节点内只给子条目时会报结构错误。
- 查询使用镜像内的字面路径。软、硬链接展示为归档链接及目标，程序不会打开宿主机的目标。管道和设备展示为类型记录。每个显式条目给出 mode、uid、gid 与 mtime；mtime 为十进制秒数字符串，PAX 小数原样保留。隐式目录没有归档属性。支持 POSIX/PAX 普通或 gzip tar；镜像布局索引、注册表、容器运行时、Windows 属性、xattr 和 inode 别名解析均超出本工具范围。
- 每层完成校验后再应用。规范化重名、非法父路径、非空白化文件和同层父子类型冲突会报错。归档须有两个 512 字节的零结束块，剩余填充必须为零； gzip 流读至末尾验证校验和。内存规模主要取决于条目与名字数量。JSON 中层号可在 layers 表查到归档位置。

## 复现

```sh
python3 v0.py
python3 -m unittest -v
python3 fixtures.py examples
python3 lineage.py trace /share/cache/en/list --json examples/*.tar.gz
```

[设计、参照和验收](DESIGN.md) · [V0 实验](evidence/v0.json) · [V1 查询](evidence/v1-path.json) · [V1 最终清单](evidence/v1-tree.json) · [版本记录](VERSIONS.md)

## 最终版证据

```sh
python3 -B measure_query.py
```

在两层各有 512 个文件的重复路径工作负载上，单路径查询传入哈希函数的数据从 16,384,000 字节降至 32,000 字节，返回报告逐字段相同。输出已去掉每次不同的临时目录。实际压缩流仍会解压至末尾。[V2 测量](evidence/v2-query-work.json) · [V3 测量](evidence/v3-query-work.json) · [V3 清单](evidence/v3-tree.json) · [V3 路径历史](evidence/v3-path.json)

还用 Docker 官方 hello-world 的 linux/amd64 版本检查了同一入口。镜像 manifest 为 sha256:d1a8d0a4eeb63aff09f5f34d4d80505e0ba81905f36158cc3970d8e07179e59e，其 gzip 层为 sha256:4f55086f7dd096d48b0e49be066971a8ed996521c2e190aa21b2435a847198b4。取得该 blob 后运行 `python3 lineage.py trace /hello --json 层文件`，可比对 10,072 字节的成员摘要。产品及内置示例完全离线。[公共镜像记录](https://github.com/docker-library/repo-info/blob/master/repos/hello-world/remote/latest.md) · [保存的真实查询](evidence/hello-world.json) · [独立审查](../_lab/batches/20261201-f9ea0616/reviews/P06-review.md)
