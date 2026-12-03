# 四格转盘，可以交换吗？

从左到右把初始牌面标成 A、B、C、D。想保持 A 在原位，让其余三个标签分别去 C、D、B。执行 `python3 sieve.py check examples/square.json examples/square.chain.json`。这份证书与项目一起提供。

|动作|A 所在位置|B 所在位置|C 所在位置|D 所在位置|
|---|---|---|---|---|
|初始|A|B|C|D|
|转盘前进一格 rotate|B|C|D|A|
|交换 A、B 位置上的物件 swap|A|C|D|B|

如果颠倒按钮顺序，会得到 C、B、D、A。四层轨道长 4、3、2、1，共 24 种可达状态。[完整求解输出](evidence/square.json)

再把交换按钮拆掉，只保留转盘，并要求互换 B、C。运行 `python3 sieve.py solve examples/locked-ring.json`。第一层允许 A 去任意点，目标要求它留在 A。能让 A 留在原地的转盘动作总效应只有恒等。第二层 B 的轨道只有 B，所需的 C 不在其中，四种转盘状态均不能实现目标。[失败轨道输出](evidence/ring.json)

## 十二格逆序，每次接着按

在 [十二格实例](examples/reverse-twelve.json) 中将 A–L 倒排。完整词有 694 下。运行以下命令可保存证书、从第 129 下开始查看、再直接查看最后四下。

```sh
python3 sieve.py solve examples/reverse-twelve.json --save reverse-proof.json --steps 0
python3 sieve.py check examples/reverse-twelve.json reverse-proof.json --offset 128 --steps 4
python3 sieve.py check examples/reverse-twelve.json reverse-proof.json --offset 690 --steps 4
python3 demo_pages.py
```

最后一条命令重新开始，每 128 下启动一次独立检查进程，用位置上的牌模拟各步并对照每页起点。第 4 下是 rotate 的逆向操作，第六页按完后原标签所在位置依次为 LKJIHGFEDCBA。[六页实录](evidence/demo-pages.txt)
