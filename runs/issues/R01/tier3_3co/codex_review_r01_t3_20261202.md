## 独立复核结论：`RETURN_FOR_REWORK`

Commit `3ae53b32c85567f53a437916d711f37756e5d5ba` 的技术复现通过。原文抽核发现两处影响机器人业务归因的断言，修订后再验收。

### 实跑证据

- 临时 detached worktree 基线 **9/9 PASS**，退出码 `0`。用固定时间戳 `2026-12-02T13:36:00+08:00` 重建，**0 个脏文件**。
- 将 `attribution_review.json` 的时间戳改动 1 字节，V06、V08、V09 失败，退出码 `1`。恢复后 **9/9 PASS**，退出码 `0`，**0 个脏文件**。
- 临时 worktree 已用 `git worktree remove --force` 清理，主工作区跟踪文件未被修改。

### 官方原文抽核

S05 五项指标 × 三家公司与冻结表 **15/15 一致**。以下 M08 用半年报经营现金流净额除以归母净利润复算。2025 年报和 2026 半年报的混合收入金额均吻合，三家两期纯机器人收入均应保留 `UNKNOWN`。

| 公司 | 混合收入，2025 全年 → 2026H1 | 2026H1 合同负债 / 在建工程，元 | M08 / RH04 |
|---|---:|---:|---|
| 昊志机电 | 5.0514 亿 → 3.2036 亿 | 22,264,958.90 / 104,709,805.18 | 0.222189，触发 |
| 固高科技 | 4.7317 亿 → 3.7354 亿 | 9,239,520.50 / 5,156,275.28 | −0.009842，触发 |
| 金力永磁 | 3.00 亿 → 2.61 亿 | 156,453,567.09 / 472,162,123.50 | 2.608786，未触发 |

### 返修项与采用边界

1. **固高科技的增长归因证据不足。** 半年报 PDF 第 12 页支持运动控制核心部件拉动增长。核心部件及系统覆盖多个通用工控下游，机器人贡献仍 `UNKNOWN`。应将 `CORE_ROBOT_DRIVER_WITH_MIXED_SCOPE` 改为 `MIXED_OR_UNQUANTIFIED_DRIVER`，或补充足以支持机器人驱动结论的原文证据。
2. **金力永磁的转子产线与在建工程余额缺少勾稽。** 半年报 PDF 第 87–88 页支持在建工程总额及年产 2 万吨磁材项目余额。第 13、18 页披露转子自动化产线已建成，但原文未把该产线对应到期末在建工程余额。应删除“在建工程含具身机器人电机转子产线建设”的断言，将其余额归属留为 `UNKNOWN`。

三家可保留 `R03_PRIORITY_A` **候选分流**，昊志机电和固高科技须随分流保留 RH04 核查项。复核范围限于本次三家公司及 `2026-10-25` 知识截止日。本结论不放行 R03/R04。

**原文定位（PDF 页序）**

- 昊志机电，年报第 34–35 页、半年报第 8、26–28 页。 :codex-file-citation{path="C:/Users/zhangjianmei/Documents/ChatGPT/机器人企业行业拐点研究/robotics-inflection-research/sources/collection/originals/300503/annual_2025/DOC-6D90B7996578185B.pdf" purpose="source"} :codex-file-citation{path="C:/Users/zhangjianmei/Documents/ChatGPT/机器人企业行业拐点研究/robotics-inflection-research/sources/collection/originals/300503/h1_2026/DOC-526AAF546AFEBA1A.pdf" purpose="source"}
- 固高科技，年报第 13 页、半年报第 7、12–13、48 页。 :codex-file-citation{path="C:/Users/zhangjianmei/Documents/ChatGPT/机器人企业行业拐点研究/robotics-inflection-research/sources/collection/originals/301510/annual_2025/DOC-15E7B10078D8845B.pdf" purpose="source"} :codex-file-citation{path="C:/Users/zhangjianmei/Documents/ChatGPT/机器人企业行业拐点研究/robotics-inflection-research/sources/collection/originals/301510/h1_2026/DOC-200BF750C8A6F81C.pdf" purpose="source"}
- 金力永磁，年报第 12 页、半年报第 8、12–13、18、20、87–88 页。 :codex-file-citation{path="C:/Users/zhangjianmei/Documents/ChatGPT/机器人企业行业拐点研究/robotics-inflection-research/sources/collection/originals/300748/annual_2025/DOC-E7BA08ABDEDD1D87.pdf" purpose="source"} :codex-file-citation{path="C:/Users/zhangjianmei/Documents/ChatGPT/机器人企业行业拐点研究/robotics-inflection-research/sources/collection/originals/300748/h1_2026/DOC-D8C9FB4810FF707C.pdf" purpose="source"}