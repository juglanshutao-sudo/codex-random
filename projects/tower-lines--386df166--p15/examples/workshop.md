# Two crossings · 双交换诊断练习

原创排练任务，CC0 1.0。可复印本练习并替换钟号或位记法。先在纸上写出四口钟的起始行，试验连续两次全交叉，再做一次 14。将第一处撞行的变序号圈起，再运行：

```sh
python tower.py 4 xx14 --leads 1 --bell 3 --title 'Two crossings'
```

起始 1234 → 2143 → 1234 → 1324。第 0 与第 2 行相同；第 2 行后还有一变，故它不能作为获准的终点闭合。试将记法换成 x14，一直重复完整 lead：第 8 变才允许第一次回到 1234。每次交换的位置与每口钟可由读者亲自用四张卡核对。

## Turn at the Quay · 回港练习

这份原创排练页以 Plain Bob Minor 的六段为一组。带领者照次序给两次 bob、两次 single，学员跟 3 号钟。先练前 36 变，记下三个段末的 place bell，再做第二半段。段尾位记法采用传统调用：普通 12、bob 14、single 1234。[位记法实例](https://www.pchurch.org.uk/ringing/01_method_ringing/08.01_method_notations.html)

```sh
python tower.py 6 'x16x16x16,12' --title 'Turn at the Quay' --bell 3 --leads 6 --call 2:14 --call 3:1234 --call 5:14 --call 6:1234
```

六次 lead head 依次是 135264、135642、153426、132564、132645、123456。可从 [练习单](../editions/turn-at-the-quay.html) 或 [72 变见证](turn-at-the-quay.json) 交叉查阅。这段练习的文字与排印以 CC0 1.0 提供；传统方法及常见调用为公开规则，六段组合不主张历史首创。
