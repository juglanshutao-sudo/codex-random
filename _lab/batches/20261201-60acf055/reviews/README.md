# 如何复核本批的独立评审

每份评审列出实际任务、观察范围和被审版本。四项探索的三份报告分别覆盖问题与文献、方法与实现、独立复现与反例。项目 README 给出日常用法，快照回执同时保存提交与项目树对象号。

## 在自己的检出中还原一份评审现场

以 P01 V1 为例，在仓库根目录运行以下命令。目标目录应为空。其他槽位替换回执文件名即可。

```sh
python3 - <<'PY'
import json, pathlib, subprocess, tempfile
r = json.loads(pathlib.Path('_lab/batches/20261201-60acf055/receipts/V1-P01.json').read_text())
tree = subprocess.check_output(['git', 'rev-parse', r['source_commit'] + ':' + r['project_path']], text=True).strip()
assert tree == r['project_tree']
dest = tempfile.mkdtemp(prefix='lab-review-')
with tempfile.TemporaryFile() as archive:
    subprocess.run(['git', 'archive', tree], stdout=archive, check=True)
    archive.seek(0)
    subprocess.run(['tar', '-xf', '-', '-C', dest], stdin=archive, check=True)
print(dest)
PY
```

在打印的目录执行报告中的命令。报告出现的 `/workspace/review60/V1-P01` 等绝对路径可替换为打印的路径。新建结果目录用于重跑，保留原始证据作比较。浅检出缺少历史提交时先从批次工作分支获取历史。

独立复算脚本的原稿收录在 [probes](probes/)；子目录由职责与槽位命名。运行命令引用的临时工作目录由复验者自行新建。
