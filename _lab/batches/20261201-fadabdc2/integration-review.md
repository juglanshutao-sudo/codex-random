# 批次预备包只读核对

**16 个固定代码版本中的 32 个主产物与证据路径均存在，16 项用户运行入口均已实际启动成功。需求证据支持计入七项。** 独立评审为 24 份初评、24 个终审责任，P01 另保留 Gamma 的一次 V4 定向复验。此核对只审查批次打包与表述，不增加作品独立评审人数。

## 已发现并回查的修正

1. **P02 的 115,200 条估计包含对照和描述性周期。** 我直接用 csv.DictReader 读取 evidence/resonance/queries.csv.gz。十个周期各有 11,520 条。主要留出对比采用 32、48、64 与 15、17、31、33，共 80,640 条。已知阳性 16，以及描述性 30、34，合计另有 34,560 条。初稿把全部 115,200 条称为留出估计。新 entries.json 已写明总数与留出数，报告的 10.645 个百分点对应该主要对比。
2. **P16 应计为第七个有真实需求证据的项目。** 我直接打开三份一手资料。Potter 具体描述部分材料难以维持绳序，并逐步说明左右手交替的过绳与穿绳。Waddington 的示范先用五种颜色，随后展示五股仅四色的实际成品。NRICH 要求将编织步骤以数字记下，交给同伴依说明复作。项目给每股绳使用稳定代号，逐次记录上下关系，转写并验证了 Potter 的四次交叉，末序为 B E A C D。新 finalize.py 的 demand 集合、生成的 P16/project.json 和批次报告均已计入 P16。未做实体工作坊试用，证据限于已记录的工作流程和软件输出。[Potter](https://www.seekyee.com/Slings/howtos/5strand2.htm) · [Waddington](https://backstrapweaving.com/tutorials/tutorial-5-strand-flat-braid/) · [NRICH](https://nrich.maths.org/articles/plaiting-and-braiding)
3. 原六项证据也可逐项追溯。P05 的观测者讨论涉及拥挤视场中的逐星天空环；P06 的 Hypothesis 已报告误挂到幸存重复引文的案例；P07 的 QLab 与 UAF 手册给出自动与手动提示工作流；P08 的 LilyPond 工作流、回归谱和出版 MusicXML 样本展示书写音/实音的校核任务；P11 有实测带标签的传感器数据及原作者比较分类模型的代码；P13 的 ChoreoVis 访谈和 ChoreoRoom 使用者举例说明静态队形间绕行的实际困难。P08 的独立审计表、P11 的人工标签更正工具等具体产品选择属于基于工作流的推断。报告最新稿已把七项证据分别链接到相应项目。

## 用户命令与实际产物

使用 versions.tsv 对应的 V3/V4 SHA 经 git archive 提取每个项目，逐条运行 entries.json 的命令。14 个非服务命令退出码全部为 0。P05 使用已安装其依赖的 /tmp/apcard-fad-venv/bin/python。P01 成功生成条件采样结果；P03 给出上限 3、19 个周期和 38 个合法次序；P06 创建裁决导出；P08 输出 CSV；P10 从种子 619 新渲染 768×432、528 帧影片；P11 输出诊断计数；P13 在 3.5 拍算出相同位置；P14 给出分母 113；P16 生成四张正反向工作页。P09/P15 的默认沙盒拒绝套接字，允许本地端口后分别按原命令在 127.0.0.1:8000 启动，GET / 均返回 200，响应分别与 4,322 和 2,710 字节的实际 index.html 完全一致。两项游戏的完整交互验收另见随包日志。

## 固定版本、路径与整合

- 对 24 份初评逐份取出实际 SHA。部分评审在后续总提交取样，按项目路径排除 docs/reviews 后，与登记 V1 的实现相同；典型为 P06-delta 使用 5d7978e56815，记录的 V1 是 780b75bc7661。P01 初期 Gamma 所用不同总提交也只多了 Alpha 的评审文档。终审与被审提交均吻合。P01 的 Alpha、Beta 固定在 2dc4893c3c4a，Gamma 对 55bda6c29ab9 做 V4 回归，最终元数据准确区分。P07 是 delta、P10 是 epsilon，最终清单与实际落盘的报告一致。
- 按包中 acceptance/summary.json，16 个槽位有 22 条测试命令，逐条原日志退出 0，且各自提交与版本表一致。直接运行批次 verify.py 返回 “Verified 16 project records and 24 independent review entries.” 对批次 README、report 及每项 README、docs/review 中的 439 条本地 Markdown 链接逐项解析，无缺失目标。协调仓库中的 1b4bd5c04280af0ccdeb293be8a441a873b08e9a 含 16 个登记对象，P01/P16 序号为 610/625；origin/lab/coordination 上同路径的 16 个对象都存在。
- **需在默认分支整合后核对公共目录。** 在此次工作分支快照运行 `python3 -B _lab/catalog/build.py --check` 仍返回 1，提示 “Index needs rebuilding: README.md”。工作分支的批次验证已经成功。公开默认分支的最终状态、推送和回读不属于此次只读核对。
- **P13 项目元数据的自助验证命令不完整。** 本次看到的 project.json.verify_command 是 `python3 -B verify.py`。acceptance/P13.txt 证明该命令只跑轨迹、场图和输入检查，第二条 `python3 -B verify_print.py` 才回读醒目的 8 页、66 个拍点结果。README 和批次 replay.py 已有第二条。建议将它也加入 finalize.py 产生的 P13 单项验证命令，再更新元数据。
- **报告中“从任意项目……查看来源与许可证”比实际提供范围广。** 此快照的仓库根没有 LICENSE 或 COPYING，P01/P02/P03/P09/P14 的 README 也未指明本作品的许可文件。可准确写成“查看来源，以及适用的第三方使用条款”，保留确实附本作 LICENSE 的项目自身说明。此项属于文案范围，不需推定或增设授权。
