# 独立评审 · V1

2026-12-02，评审人 /root/p14。检查版本 c7e6cf7，运行目录为本项目根目录。执行 `sha256sum -c evidence/v1-sha256.txt`，十项内容全数吻合。检查了 README、立项记录、示例输入、搜索与重放源码。已通过标准库测试，已从真实 CLI 重新运行比较、见证导出与重放。接受核心模型，退回一个凭据与输入解析问题进行 V2 修正。

## 从命令回到结果

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -v
python3 -B litmus.py compare examples/sb.json --json
python3 -B litmus.py witness examples/sb.json TSO --pick '{"T0.rax":0,"T1.rax":0}' > /tmp/review-sb.json
python3 -B litmus.py replay /tmp/review-sb.json --json
python3 -B litmus.py compare examples/sb.json --limit 33 --json
python3 -B litmus.py compare examples/sb.json --limit 34 --json
```

8 个测试通过。SB 的 SC 访问 13 个状态，结果为 01、10、11。TSO 访问 34 个状态，另有 00。对 SB、双侧栅栏、单侧栅栏、MP、转发用例，每个 TSO 结果均重新导出和回放，一共 15 份，最终寄存器均与请求吻合。五个输入的见证长度分别为 6、8、7、6、7。SB 有四条必须发射的指令，同时两个写均须额外发布，六步满足可独立推出的下界。双侧栅栏恢复到三种结果。检查 00 的第 5 帧，T1 读到 x 的旧值时 T0 的写仍在自己队列，最后两队列均空。

SC 上限 12 返回 12 个状态、2 种结果和未穷尽，13 恰好穷尽。TSO 上限 33 只报告 3 种已见结果，上限 34 得到 4 种并穷尽。上限 1 时两者均 0 种未穷尽。非法布尔型内存初值以 2 退出，有定位到 memory 的错误。

## 需要修改 · 重复 JSON 字段会悄悄改写实验含义

```sh
printf '%s\n' '{"memory":{"x":0,"x":7},"threads":[[["read","x","r"]]]}' > /tmp/review-double.json
python3 -B litmus.py compare /tmp/review-double.json --json
python3 -B litmus.py witness examples/sb.json TSO --pick '{"T0.rax":99,"T0.rax":0,"T1.rax":0}'
sed 's/"model": "TSO"/"model": "SC", "model": "TSO"/' demo/sb-00.json > /tmp/review-dual-model.json
python3 -B litmus.py replay /tmp/review-dual-model.json
```

三个命令均以 0 退出。第一个悄悄选择 x=7；第二个将内部冲突的查询折叠为 00；第三个接受同一凭据内相互矛盾的 SC 与 TSO，并显示已验证。出错发生在两个 `json.loads` 的入口，重复值在进入模型检查器前已经丢失。请让程序文件、重放凭据、`--pick` 三种输入对重复字段均以 2 退出并指明字段。复验门槛是三个反例均被识别，现有无歧义输入与 15 份合法重放保持可复现。
