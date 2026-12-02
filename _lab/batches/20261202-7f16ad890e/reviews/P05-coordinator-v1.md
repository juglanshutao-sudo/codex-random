# P05 额外集成复查

版本 7237441c0bc097d295322c1781187ece8476dd2e。批次主智能体 /root 未编写转换实现。Linux CPython 3.12、SciPy netcdf_file 生成 CDF-1，站号 123、三个已分配样本，整数 time 的 standard_name=time，值 [-2147483647,60,120]，单位 seconds since 2001-01-01，省略 _FillValue。

执行 python ragged.py audit 输入，退出 0，返回 samples=3、warnings=[]。第一个时间值为 netCDF NC_FILL_INT。当前 check_measurements 只检查显式填充值，而布局标记已经检查默认填充值。在实际时间缺测的归档里工具会把未观测值当成合法的第一时间。请对时间坐标作原编码下的显式与隐式缺测判断，核对属性值有效性，并以实际 CDF 文件验证转换没有产生输出。请区别科学变量的缺测保留与已分配站点时间的承诺。
