# Course Crate 独立终审

评审者 /root/finish_d，2026-12-02 UTC，审查版本 `8e71c2c1f46b1c4a48fe223be7e4cf81f4b258eb`。我未参与 P07 的实现，读取了 P14 初审、URI 解析、反向资源图索引和见证输出，并用 Python 3.12.14 在临时目录生成 ZIP，从公开 CLI 核对。

## P14 的反例

从随附 Adapt 控制包读取原清单与 HTML。将清单内两处入口替换为 `course//index_lms.html`，归档中只存 `course/index_lms.html`。实得退出 1，唯一活动 blocked，启动项和声明文件分别报告 invalid_path。将清单恢复为单斜杠、保持归档成员不变，实得退出 0，活动 ready，诊断列表为空。已关闭 P14 记录的错误放行。

## 独立的分支和修复对照

我创建四个资源，R 依次依赖 A、S，A 依赖 B，B 依赖 S。从 R 和 B 各启动一个活动，所有资源的入口为包中同一个 start.html，只有 S 另声明 credit.txt。删除 credit.txt 时 CLI 返回 1；从 R 到 S 虽然先遇到三跳路线，JSON 与 CSV 给出的见证都是一跳 R → S。另一活动返回 B → S。两条均指向诊断 0，类型 missing_file。文本报告也含同样两条链。将 credit.txt 放回并重新打包，JSON、文本、CSV 命令均返回 0，两个活动都 ready，JSON 中的阻断原因消失。

## 复跑记录

```sh
python3 -B -m unittest -v
python3 -B evidence/v2_source_probe.py
python3 -B evidence/v3_probe.py --deep
```

22 项测试通过。源探针核对了原样本的四个 Git blob。三份 Moodle 输入分别给出 invalid_xml、misplaced_manifest 和 missing_manifest。深链实测 1,200 个资源和 80 个活动，每个活动均得到 1,199 条边的见证，经反查共用一条诊断。

**终审通过。** 已复核离线包的入口判定、共享缺件传播、最短原因链和修复后的正常发布状态。此结论限于静态清单和归档成员；本次未在 LMS 中执行课程。
