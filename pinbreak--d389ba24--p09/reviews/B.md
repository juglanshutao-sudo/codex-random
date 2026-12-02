# pinbreak · 独立评审 B

被审版本为批次 20261201-d389ba24 的冻结提交 `74822316803e9bf0807d4fc2195f5d47863d6798`。评审者 /root/review_b 未参与实现。以下命令在项目目录下执行，采用 Linux、CPython 3.12.14；证据和试验产物分别在 evidence 与独立临时目录。项目顶层 Python 文件按名排序、串联文件名、NUL 与原始内容后的 SHA-256 为 `efb42600868c74ca143d479c0f6602c4283b8cc92a6f75fb94e863a4d7e4b25f`。

## 核心实现、实玩与交付

运行 `python -B -m unittest -v`，6/6 通过（含宽 12 的 4096 种棋盘独立 mex、无效棋谱、极限宽度和 CLI）。从规则检查两侧分裂后的 Grundy 异或、中央对称去重和真实坐标枚举；大师在存在零后继时选择该后继。初盘在持久记录中保留，落子重演验证，写入采用同目录替换。README 的主入口、示例、棋谱及导出证书均在目录内。

```sh
printf 'hint
7 2
1 2
5 1
3 1
' | python -B pinbreak.py play --board XXX.X.XX --opponent local --save /tmp/b-pin2.json
python -B pinbreak.py replay /tmp/b-pin2.json
printf 'hint
4 2
1 1
quit
' | python -B pinbreak.py play --board XXX.XX --opponent local --save /tmp/b-pin.json
printf '2 2
5 2
' | python -B pinbreak.py resume /tmp/b-pin.json
python -B pinbreak.py replay /tmp/b-pin.json
python -B pinbreak.py solve XXX.XX --certificate /tmp/b-cert.json
```

第一局 4 手走完，连续局值 0→2→0→1→0，后手获胜；第二局尝试跨缺口，得到交互错误，实际保存一手，恢复至 3 手终局，先手胜。证书包括 8 个合法后继坐标和两种交零走法。可明显感知分裂与镜像应对机制。

## 边界与提示问题

1. `python -B pinbreak.py play --board ... --save /tmp/b-empty.json` 返回 2，`solve ...`、读谱和重放均可处理零钉终盘，README 又允许 1–256 位任意 X 或点。建议让零手终盘正常保存、重放，或精确统一准入规则。
2. 实玩第一局的初盘是零局面。`hint` 只说每一手都给对手赢的机会，没有像 README 承诺的那样给出一手。建议同时说明无制胜手和一个可落的具体位置（可展示其后继与制胜回应），避免误认成存在必胜解。

V1 核心玩法成立，两处交互约定待独立复验。
