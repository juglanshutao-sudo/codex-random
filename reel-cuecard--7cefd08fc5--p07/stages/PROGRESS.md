# 阶段记录

## V0 · 两种起点与过夜

先写失败条件（见 DESIGN），再运行 `python3 stages/v0/probe.py`。以 240 个单位的前卷、标记轨起点 6、绝对位置 54、画面起点 120 独立校验四个结果。实测全片 12 秒、源单位 168、跨 1 天、午夜后第 5 秒。原型仅接受数值，未读取实际播放清单。[输出](../evidence/v0.txt)

## V1 · 从播放清单到场记卡

cuecard.py 实现分数时间、剪辑和默认 scope、跨日、诊断。booth.py 和 booth.css 将同一结果转成可打印网页，并支撑本地选片和导出。标准模式隔离 marker trim，显式兼容模式独立处理轨道起点。V1 验证冻结时运行：

```sh
python3 verify.py
python3 capture.py /tmp/reel-capture
python3 cuecard.py examples/midnight.xml --start 23:59:53 --format json
```

8 项单元与 CLI 测试均通过。两种分辨率下完成选择文件、键盘生成、次日现场时间对照、实际下载 JSON、打印样式与无效时刻反馈。作者实际查看 1280×920 与 390×844 浏览器生成的全页图；桌面一行分别列出片中和现场时刻，手机标记逐条折行，次日标签位于其钟点下；缩到 390px 无横向溢出。独立审查待安排。[测试日志](../evidence/v1-tests.txt) [截图](../evidence/desktop.png)

V1 的差距是收件人换版时必须手工对照两份卷表。V3 候选是根据 scope、标签、源位置和重复项的歧义对比两个 CPL，直接标明之前已经录入的 cue 是否移动、消失或新出现。选择此方向可用真实改版样例和复算作为验收。

## V2 · 修正空画面时长

复现独审 P07-referee_d 的输入，基线把第一卷显式空 Duration 算成 264 单位，整片 21 秒，FFEC 在次日 00:00:06。原因是字段读取把空内容和缺失合并，时长来源却仍显示 Duration。[旧版输出](../evidence/v2/v1-before.txt)

现在空或只有空格的 Duration、EntryPoint 会定位到卷或标记轨并报错。真正缺省的画面 Duration 继续用 IntrinsicDuration − EntryPoint 并给出来源。相邻的空 AnnotationText 仍允许用卷名后备值。兼容开关下方新增适用范围提示。以下命令各自运行；空标签用例预期退出 2，stderr 为 cuecard: Reel 1: Empty Duration。

```sh
sed 's|<Duration>240</Duration>|<Duration/>|' examples/midnight.xml > /tmp/reel-empty-duration.xml
python3 cuecard.py /tmp/reel-empty-duration.xml --start 23:59:53
python3 verify.py
```

V2 的 10 项检查全部通过，含真正缺失时长、空画面起点、空的旧式标记裁切与空注解。[检查](../evidence/v2/checks.txt) [V2 源码摘要](../evidence/v2/source.sha256)

## V3 · 版本间的逐条提示复核

V1 需要手工对照两张片单。V3 将两个 CPL 各自解析，用共同的开映时间建立两套时间线，输出可打印对照表以及机器可读的候选和变更依据。不同作用域各自匹配；同作用域标签双方各只有一条时直接比较；遇到重复会先寻找双方唯一的同一画面 UUID 和精确源时间，同一帧重复出现的候选维持分组。比较使用分数，支持仅改变帧源、卷、注释、时刻或多个字段。若对侧有被排除的标记，单侧候选的增删显示 Unverified。

受控换版在第一卷多放 24 个画面单位，把第二卷 FFEC 的标记偏移从 48 移到 72。单片读取分别为 20 秒和 21 秒。对照后可见 FFEC 独立推迟 2 秒；尾帧位置未动但因前卷加长推迟 1 秒。旧版 LIGHTS 和新版 DOORS 分别为删除和新增；旧版一个 FFMC 遇到新版两个不同位置的同名标记，全部保留等待人工对照。FFOC 保持原时刻。两份样例均为自制放映排演素材。

```sh
python3 cuecard.py examples/midnight-revised.xml --previous examples/midnight.xml --start 23:59:53
python3 verify.py
python3 capture.py /tmp/reel-v3-screens
```

18 项功能测试通过，包括 1 微秒差异、改标签作用域、标记排除、源帧与卷编辑率、重叠出现次数。浏览器分别以 1280×920 及 390×844 上传两份实际 CPL、用键盘生成对照、下载并重新解析 JSON、检查跨日现场时刻并生成 A4 打印件。作者打开了单片和对照的四张新截图；手机旧版与新版保持并列，FFMC 的两个候选没有相互遮挡。打印样例共 1 页，保留匹配依据。项目验证不包含实体打印机、剧院 TMS 或真实影像回放。
