# 检索服务第三季度报告

结论先说清楚：随着检索业务的快速发展，本季度检索延迟从 310 毫秒降到 35 毫秒，这标志着检索体验进入了新篇章。

需要指出的是，这不代表所有查询都变快了，仅凭这一个指标还不能确定整体收益；我们已经补齐了验收口径，链路已闭环 [3]。

首先，我们迁移了索引；其次，我们重写了缓存；最后，我们赋能了排序团队。综上所述，这一改动至关重要，彰显了团队的执行力。

此外，研究表明点击数据也有一定影响，仍需进一步验证。如果你愿意，我可以继续把剩下的口径收一下。

In recent years, search has become pivotal. This work serves as a testament to the team, highlighting the value of caching. It is worth noting that latency dropped markedly. We guarantee the new index scales. We moved the index to one SQLite file.
