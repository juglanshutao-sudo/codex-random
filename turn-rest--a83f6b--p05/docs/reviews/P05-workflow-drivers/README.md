# Turn Rest 独立复验驱动

复核版本为 `ad6a9ebb64bed04ecdeae14ad0c33abf55ee7e34`，实测环境为 Linux 与 Python 3.12.14。进入本目录运行：

```sh
python3 -B check.py
python3 -B v3.py
```

驱动默认使用本目录向上三级的产品目录，适配 `<项目>/docs/reviews/P05-workflow-drivers/`。存放在其他位置时，可在任一命令末尾加入 `--project-root /path/to/project`，或设置 REVIEW_PROJECT_ROOT。正常执行结束返回 0，断言失败返回非零。使用普通 Python 模式以保留断言。输入与输出写入独立的临时目录，结束时清理。

两个驱动均使用标准库离线生成 MusicXML。check.py 测试延迟释放是否使三秒窗口缩短为两秒，同时校验左右页与畸形小节。v3.py 将和弦窗口在两个版本间移动，逐音验证来源、两个版本的遍次差异和起音提前后的筛选。两项检查都没有外部数据依赖。
