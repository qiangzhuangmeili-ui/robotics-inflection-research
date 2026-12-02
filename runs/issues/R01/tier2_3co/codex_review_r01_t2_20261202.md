## 独立复核结论：`ACCEPTED_WITH_LIMITS`

验收对象为 commit `36286a9760adadc7e4cf2cbf80fa87a94c24abe7` 的 R01 TIER_2 三家扩展包。名单与 R00 TIER_2 验收记录一致，三家原报表抽核支持交付的 R03 分流。

### 实跑证据

- 干净 detached worktree 中，`verify` **10/10 PASS**，退出码 `0`。固定时间戳 `2026-12-02T09:00:00+08:00` 重建逐字节一致，**0 个脏文件**。
- 对 `attribution_review.json` 改动 1 个字节后，`verify` 退出码 **`1`**，V07 检出交付文件摘要不符。恢复原始字节后再次 **10/10 PASS**，退出码 **`0`**，工作树干净。
- `git worktree remove --force` 退出码 `0`，临时目录及 Git worktree 登记均已清除。主工作区跟踪文件未被修改。

### 原文与上游抽核

- **S05**：M04、M08、M10、M11、M12 共 **15/15** 与冻结表逐格一致。原报表复算中，瑞鹄 M04 直接计算为 `-1.869796 pp`，先将两期毛利率各舍入至六位再相减为冻结值 `-1.869795 pp`，分流判断一致。
- **申昊科技 `R03_OBSERVE_OR_DEFER`**：2025 年报 p27–28、2026 半年报 p7、25、55 支持“智能机器人”产品线收入 **4,531.42 万元 / 1,939.20 万元**，H1 合同负债 **8,623.13 万元**、扣非亏损 **6,724.54 万元**。收入口径限于单列产品线，纯本体金额仍未拆分。H1 收入增长主要来自监测检测及控制设备，家储收入同比 **下降 0.61%**，交接稿的增长归因须按此解读。 :codex-file-citation{path="C:/Users/zhangjianmei/Documents/ChatGPT/机器人企业行业拐点研究/robotics-inflection-research/sources/collection/originals/300853/annual_2025/DOC-91FDB2269446C0B6.pdf" purpose="source"} :codex-file-citation{path="C:/Users/zhangjianmei/Documents/ChatGPT/机器人企业行业拐点研究/robotics-inflection-research/sources/collection/originals/300853/h1_2026/DOC-1286C41EA4C5DE43.pdf" purpose="source"}
- **华中数控 `R03_OBSERVE_OR_DEFER`**：2025 年报 p34–35、2026 半年报 p7、23、26、52 支持 FY25 混合收入 **5.3341 亿元**，其中自制本体 **2.8693 亿元**。H1 混合收入 **1.2672 亿元**、同比下降 **19.05%**，纯本体为 `UNKNOWN`。H1 合同负债 **2.0190 亿元**、扣非亏损 **1.3353 亿元**，披露的两家机器人子公司均亏损。 :codex-file-citation{path="C:/Users/zhangjianmei/Documents/ChatGPT/机器人企业行业拐点研究/robotics-inflection-research/sources/collection/originals/300161/annual_2025/DOC-A2E92DC92C38758F.pdf" purpose="source"} :codex-file-citation{path="C:/Users/zhangjianmei/Documents/ChatGPT/机器人企业行业拐点研究/robotics-inflection-research/sources/collection/originals/300161/h1_2026/DOC-AB9EDE64C232E742.pdf" purpose="source"}
- **瑞鹄模具 `R03_PRIORITY_A`**：2025 年报 p18、41，2026 半年报 p10、15及三季报 p2、4、7支持 FY25/H1 汽车装备混合收入 **21.1820 / 14.2360 亿元**，9M 未拆产品，纯机器人收入为 `UNKNOWN`。H1 汽车制造装备在手订单 **50.79 亿元**，9M 合同负债 **18.2964 亿元**、扣非 **3.2544 亿元**，Q3 单季扣非同比下降 **20.94%**。优先级仅用于 R03 重点反证审查。 :codex-file-citation{path="C:/Users/zhangjianmei/Documents/ChatGPT/机器人企业行业拐点研究/robotics-inflection-research/sources/collection/originals/002997/annual_2025/DOC-85A558F2DEEF98E0.pdf" purpose="source"} :codex-file-citation{path="C:/Users/zhangjianmei/Documents/ChatGPT/机器人企业行业拐点研究/robotics-inflection-research/sources/collection/originals/002997/h1_2026/DOC-B11A79AC33B2E0D4.pdf" purpose="source"} :codex-file-citation{path="C:/Users/zhangjianmei/Documents/ChatGPT/机器人企业行业拐点研究/robotics-inflection-research/sources/collection/originals/002997/q3_2026/DOC-DF4B091E374334B6.pdf" purpose="source"}

**采用限制**：合同负债按合并口径使用，瑞鹄在手订单按汽车制造装备口径使用。机器人归属、订单履约与收入转化仍待筛后核验。