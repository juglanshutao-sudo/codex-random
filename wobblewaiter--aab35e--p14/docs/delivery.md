# 会晃的夜宵 · 交付与复验

乐手只在休止时接盘。侍者要在另一只盘子将倾时作决定，再从同一拍接手重演。

在首幕试着救盘、错过交付再退盘。演完后从自己的记录接手，对照两种走位。

[演示或可用原件](../artifacts/comparison.png) · [验证材料](../artifacts/mobile-replay.png) · [源码与完整使用说明](../README.md)

## 运行

进入本项目目录运行。 浏览器打开 `http://127.0.0.1:8000/`。

```sh
python3 -m http.server 8000 --bind 127.0.0.1
```

复验命令为 `node tests/mechanics.cjs`。依赖及可选工具见项目 README。

## 范围与评审

覆盖四幕、分岔回演和浏览器触屏模拟。实体手机和其他浏览器的触控手感尚待实测。

[游戏终审](../../_lab/batches/20261202-aab35e60dc/reviews/final-games.md)。初轮记录见 [V1 评审](../../_lab/batches/20261202-aab35e60dc/reviews/games-v1.md)。

## 立项依据

[The Ed Sullivan Show · Erich Brenn](https://www.edsullivan.com/artists/erich-brenn-plate-spinner/) · [Elevate Circus Workshops · Circus Physics](https://www.circusworkshops.co.uk/blog/enhance-your-stem-week-the-physics-and-science-behind-circus-tricks) · [Team17 · Overcooked!](https://www.team17.com/games/overcooked)

[立项目标、三个参照与近题差异](brief.json) · [批次交付回执](../../_lab/batches/20261202-aab35e60dc/report.md)
