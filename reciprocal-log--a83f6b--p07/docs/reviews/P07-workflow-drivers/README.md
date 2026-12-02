# Reciprocal Log 独立复验驱动

复核版本为 `2cab70e286008143cab814abb6dedaa1a326a0fd`，实测环境为 Linux 与 Python 3.12.14。进入本目录运行：

```sh
python3 -B check.py
python3 -B v3.py
```

驱动默认使用本目录向上三级的产品目录，适配 `<项目>/docs/reviews/P07-workflow-drivers/`。存放在其他位置时，可在任一命令末尾加入 `--project-root /path/to/project`，或设置 REVIEW_PROJECT_ROOT。正常执行结束返回 0，断言失败返回非零。使用普通 Python 模式以保留断言。输入与输出写入独立的临时目录，结束时清理。

两项驱动均会离线生成参赛日志。check.py 用种子 619310，枚举 40 场共 322 条合成记录的全部最优匹配。v3.py 核对密集场次的 1,850 条有向引用、25 条可落单记录及超过输出门限时的人工复核状态。

v3.py 的最后一项是可选的真实场次复验。不传路径时，合成场次照常完成并打印 SKIP。真实样本需从主办方取得原样四份文件。以下命令下载至新建临时目录，输出仅含汇总数字。

```sh
sample_dir=$(mktemp -d)
for station in 2e0cvn ha1ag om0wr vy2tt; do
  curl -fLsS "https://cqww.com/publiclogs/2024cw/$station.log" -o "$sample_dir/$station.log" || exit 1
done
python3 -B v3.py --logs "$sample_dir"
```

也可设 REVIEW_LOGS 指定目录。SHA-256 对照位于产品目录 evidence/v2-field.txt；完整样本结果为 14,281 行、18 行互证、0 行有提交且存在异议。报告不分发原始联系行。[2024 CQ WW CW 公开日志](https://cqww.com/publiclogs/2024cw/)
