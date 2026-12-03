<!-- notebook cell 1 (markdown) @349c5d72aae28bfb -->

# 同样的热水，十分钟后差几度？

这是演示导出机制的合成数据。两只杯子的起始水温均为 80 °C，每五分钟读数一次。

## 敞口杯

![敞口杯从 80 °C 降至 48 °C](images/2ca15e9263b636d3ddf8804962b275adf9d7b98ac05ed53de36c8041f0d1bd4a.svg "敞口杯模拟读数")

<!-- notebook cell 2 (markdown) @349c5d72aae28bfb -->

## 加盖杯

![加盖杯从 80 °C 降至 62 °C](images/78da719fbb1baa1b352a17067b92f790d13b0c807062ee3782aed4d14c605be9.svg "加盖杯模拟读数")

十分钟后两杯相差 **14 °C**。下面的代码记录这个差值。

教材中的语法示例应保持可读：`![图](attachment:curve.svg)`。

<!-- notebook cell 3 (code) @349c5d72aae28bfb -->

``` python
print(62 - 48)
```

``` text
14
```

<!-- notebook cell 4 (markdown) @349c5d72aae28bfb -->

## 复习

同一张敞口杯图再次出现。

<div>
<img src="images/2ca15e9263b636d3ddf8804962b275adf9d7b98ac05ed53de36c8041f0d1bd4a.svg" width="340" alt="敞口杯曲线">
</div>
