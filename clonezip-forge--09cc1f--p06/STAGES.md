# 阶段记录

## V0 · 模型验证

在内存构造两个原创 ZIP，实读识别同名错版和内容别名。运行 `python3 examples/v0_probe.py`，命中父卷 red-label.u4，子卷同名 blue.u1 的摘要列入拒绝证据。预期、命中与错片的大小／CRC32／SHA-1 见 [V0 输出](evidence/v0.json)。此阶段验证内容决议，清单解析、打包与模拟器验证留给 V1。

## V1 · 单机交付

加入流式读取 XML 与 ZIP、cloneof/romof 来源图、设备清单检查、按名／merge／内容匹配、错版摘要证据、新目录输出及重开逐片验收。以下为项目目录内的实际命令。

```sh
python3 examples/make_demo.py examples/input
python3 clonezip.py --xml examples/input/list.xml --machine clockj --source clockj=examples/input/clockj.zip --source clock=examples/input/clock.zip --out evidence/rebuilt
python3 -B -m unittest discover -s tests -v
python3 examples/native_demo.py --mame /tmp/lab09-pkgs/mame --zip .native/supertnk.zip
```

原创样本实得 3 片，重开逐字节一致，父卷独占片排除。缺卷与 CHD 等 17 项测试通过。交付物含可复算的原始输入与生成包。

原生外证使用 Debian MAME 0.276、本地官网 Super Tank 套件（8 片）。MAME 检查原始包退出 0。将成员交替装入两卷并改名第 2 片后，只给 MAME 看分卷，4 个成员 NOT FOUND，退出 2。用 CLI 重建后，删除所有源卷并单独指定输出 rompath，MAME 报告 1 romsets found, 1 were OK，退出 0。原始参数、每片来源、校验值和退出码在 [native.json](evidence/native.json)。Super Tank 的两卷由实验从同一机种拆出；原生核对覆盖两卷及别名，父子／merge 图由原创样本另外验证。官方游戏数据、模拟器和系统库均不随作品发布。

本阶段已具备独立复验条件，仍待独立审核。复杂设备／磁盘依赖均保留阻断报告。
