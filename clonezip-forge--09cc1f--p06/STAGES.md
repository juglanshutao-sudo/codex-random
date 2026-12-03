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

## V2 · 展开复合故障

独立评审甲在同一目标发现 CHD 与缺两片并存会隐藏可确认的芯片。新增反例测试在 V1 得到空成员表。V2 将逐片检测与打包放行分别判断，保留 CHD 阻断，并报告 1 片已选、2 片缺失和同名错片。18 项 CLI 回归通过。[回归输出](evidence/v2-tests.txt)

## V3 · 限制大型卷的解压读取

批次负责人加入 ZIP 目录候选筛选。别名候选的大小与 CRC 必须同时可能命中，命名命中或 merge 名称仍解压并核验，以记录错版。入选数据照常检查完整 SHA-1。新增扫描计数仅针对候选识别阶段。原创负载给父卷加 384 个无关、大小相同的芯片，合计 1,009,152 字节。V2 会全数解压；V3 在中央目录过滤这 384 片，只实际散列 4 项共 8,233 字节；两版本输出 ZIP 的 SHA-256 相同。保留了 19 项测试和 MAME 0.276 原生重开结果。测量仅说明所构造负载的读取量。[实验脚本](examples/scan_study.py) · [V2 原始结果](evidence/v2-scan.json) · [V3 原始结果](evidence/v3-scan.json) · [原生复验](evidence/v3-native.json)
