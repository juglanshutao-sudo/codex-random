# P11 补充终验 · 受损演出的诊断与恢复

独立评审任务 `/root/mediaengine`。本次绑定提交 `83464a302e0521fe2b5c5f99454b15aacd92bfb8`，项目树 `735cf5b651f21d6c020b0185705cdb87ff911501`。以 `git archive 83464a302e0521fe2b5c5f99454b15aacd92bfb8:ferry-siren--e4635f3d--p11` 解出临时副本。新版校验器能点名损坏的制品，恢复命令可直接用于含空格的路径及不同采样参数，原终验中的异常堆栈问题已关闭。

## 实际操作

1. 在 Python 3.12.14 下执行 `python -B check.py performance/score.json performance`。原版核过 11 个文件摘要，母带 24000 Hz、816000 帧；三分轨合成、分章拼回和 217200 帧排练文件的原曲对照均通过。
2. 用 variation.py 生成转速增加 25% 的「tour score.json」，以 `python -B siren.py 'tour score.json' --out 'Tour Set A' --rate 32000 --oversample 2` 制作第二套演出，加一份用户排练笔记。独立保存全目录 13 个文件的 SHA-256。该版母带 1088000 帧、排练音频 289600 帧，完整核查成功。
3. 在副本的 rehearsal.svg 中改写题名，文件仍是有效 SVG。运行 `python -B check.py 'Tour Set A/score.json' 'Tour Set A'`，退出 2，中文错误点名 rehearsal.svg。核对诊断中的参数后，用 POSIX shell 将最后一行原样执行：

   ```sh
   python siren.py 'Tour Set A/score.json' --out 'Tour Set A' --rate 32000 --oversample 2
   ```

   命令按本版的 32000 Hz 和二倍过采样重建。11 个清单内制品、清单自身及用户笔记共 13 个文件的 SHA-256 均恢复原值，同一校验命令重新通过。
4. 在已修好版本里删去 stem-rope.wav，同样运行校验，退出 2，改为点名 stem-rope.wav。再次原样执行该次诊断打印的命令，再次通过完整审计，13 个摘要仍与损坏前一致。两次重建得到的母带 SHA-256 都为 `61efcfc69b6ea32b17356f5fc30fcfeeacfb9b5f8cd9acce21521eae901cb4e8`。
5. 单独改动随包 score.json 的合法副标题，诊断要求先从同版备份恢复曲谱，随后按版本参数重建。恢复曲谱后，用另一个有效的原曲 score.json 去审加速版，退出 2 并提示核对输入版本；选回正确曲谱则通过。以上错误均未向观众或编谱者输出 Python 堆栈。

## 历史证据的适用范围

从上次冻结 `9d281ebc04becc0e208c4d00dd7486e4f9d640fe` 到本次冻结，限定本项目的 Git 文件差异仅为 `check.py`、`evidence/process.md` 和主写者维护的 `project.json`。两版 performance 的完整树号相同，均为 `463aea828d32ea5208539d667769989fc165ec0d`。合成器和发布代码也相同。上次终验中对同一批录音的虚拟设备按时钟播放、对分轨/章/排练片段的逐样本比较，以及在缺字段和文件大小受限时保全旧演出的实验，仍适用于对应制品与运行路径。本次在新冻结版亲自重跑校验、诊断、重建及字节比对。实体监听未开展。[上次完整终验](P11-practical-final.md)
