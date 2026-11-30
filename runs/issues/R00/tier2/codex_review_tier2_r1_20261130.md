## 最终结论 · `ACCEPTED_WITH_LIMITS`

GitHub [#44](https://github.com/qiangzhuangmeili-ui/robotics-inflection-research/issues/44) 的 R00 `TIER_2` 全部 40 家（子卡 `#65`–`#72`）通过 R1 独立复核。R0 三项必改项均已闭环。

### 重放验证证据

| 检查 | 实测结果 |
|---|---|
| 提交与环境 | `b4db6c99a1ea4bb117ceeb7a6b0c60bd6f6f8cbf`，保留原始 LF 的干净 detached worktree |
| 缺 PDF 阻断 | V04 明确 `FAIL`，98 条引文均缺少对应 PDF，`7/8 PASS, anomalies=1`，退出码 `1` |
| 全量 PDF 实证 | 联接本机原件目录后，58/58 份 PDF 的 SHA-256 与采集索引一致。98/98 条引文在登记的物理页逐字命中，比对仅忽略空白。`8/8 PASS, anomalies=0`，退出码 `0` |
| 固定时间重建 | `R00_T2_FIXED_NOW=2026-11-30T21:19:00+08:00`，退出码 `0`，`git status --short` 显示 0 个脏文件 |
| 单字节负向篡改 | 修改申昊科技年报物理 p11 的一条引文，确认仅 1 字节变化。V04、V06、V08 均失败，退出码 `1`。恢复后 0 个脏文件 |
| 清理 | 临时目录和 Git worktree 登记均已移除，原件留存 |

### R0 三项必改项闭环核验

| 必改项 | 独立核验结果 |
|---|---|
| 申昊科技 `SZ:300853` | **闭环。** 年报物理 p27 单列“智能机器人”收入 **4,531.42 万元**、占总营收 **14.51%**。半年报物理 p25 单列收入 **1,939.20 万元**、毛利率 **17.25%**。`key_unknowns_and_limits` 已承认这些披露，并将未知项限定为细分品类拆分及并表主体、子公司的收入和盈亏明细。 |
| 信质集团 `SZ:002664` | **闭环。** 三季报物理 p4–5 确认为全资子公司浙江大行科技**拟**向控股子公司鸿辉智能机器人出售存货及固定资产，金额 **1,596.19 万元**。R1 明确交割及对外机器人收入仍待证实，维持 `OBSERVE_HOLD`。 |
| V04 与验收边界 | **闭环。** V04 已移除结构校验兜底，缺 PDF 或缺 PyMuPDF 均判失败。`review.json` 保留 `SELF_CHECK`、`R04_released=false` 和 `issue_53_touched=false`。GitHub 只读查询确认 [#53 仍为 OPEN](https://github.com/qiangzhuangmeili-ui/robotics-inflection-research/issues/53)。 |

### 采用限制

- 按本批 R00 证据与分流采用。申昊科技、华中数控、瑞鹄模具共 3 家可进入 R01 财务归因，27 家维持 `OBSERVE_HOLD`，10 家维持 `OBSERVE_DEFER`。
- 98 条引文均已完成页文核验。本轮业务原文复核聚焦两家定向修订公司。混合收入保留原披露口径，未拆分金额及未证实事项保留 `UNKNOWN`。
- 沿用 `2026-10-25` 知识截止日及 27 家 H1、13 家 9M 的冻结锚定期。R04 继续暂缓。
