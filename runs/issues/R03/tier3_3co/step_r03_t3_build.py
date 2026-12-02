#!/usr/bin/env python3
"""Deterministic builder for R03 TIER_3 3-company extension (SZ:300503, SZ:301510, SZ:300748)."""

from __future__ import annotations

import csv
import hashlib
import io
import json
import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[4]
OUT_DIR = pathlib.Path(__file__).resolve().parent
FIXED_NOW = os.environ.get("R03_T3_FIXED_NOW", "2026-12-02T13:50:00+08:00")
KNOWLEDGE_AS_OF = "2026-10-25"

INPUT_PATHS = [
    "runs/issues/R03/tier3_3co/release_r03_tier3_3co.json",
    "runs/issues/R01/tier3_3co/acceptance_r01_t3_20261202.json",
    "runs/issues/R01/tier3_3co/attribution_review.json",
    "runs/issues/R01/tier3_3co/robot_revenue_scope.csv",
    "runs/issues/R02/acceptance_r02_20261126.json",
    "runs/issues/R02/industry_signals.csv",
]

CASES = [
    {
        "security_id": "SZ:300503",
        "stock_name": "昊志机电",
        "anchor_period": "20260630",
        "r02_topic_id": "R02_T01",
        "knowledge_as_of": KNOWLEDGE_AS_OF,
        "product_line_separation": "已量产混合收入线：转台/直线电机/减速器等功能部件（FY25 2.20亿/+19.91%；2026H1 1.66亿/+78.25%，占14.23%，毛利率38.93%/+3.56pp）与运动控制产品（FY25 2.85亿/-9.11%；2026H1 1.54亿/+15.00%，占13.24%，毛利率42.25%/+0.83pp），两项合计占27.47%，纯机器人收入UNKNOWN；早期/原型线：谐波减速器/无框力矩电机已批量用于协作按摩机器人并适配头部人形机器人原型测试（独立收入UNKNOWN）；非机器人主业：主轴类产品（2026H1 8.16亿/+79.73%，占69.96%，毛利率44.11%/+9.47pp）。",
        "two_period_comparable_facts": "同报告期H1对比(2025H1 vs 2026H1)：集团总营收11.66亿(+65.86%，上年同期7.03亿)、归母净利2.32亿(+266.57%，上年同期6,338万)、扣非净利2.17亿(+390.85%，上年同期4,422万)、综合毛利率42.45%(+6.61pp)；经营现金流5,162万(+115.02%，M08=0.222触发RH04)；合同负债2,226万(较年初+73.41%)、在建工程1.05亿(较年初+45.02%)。",
        "alternative_explanations": "①PCB/3C主轴强周期主导：主轴类产品占营收近七成且毛利率暴涨+9.47pp，本轮扣非暴增391%的核心推手是主轴景气而非纯机器人爆发；②RH04现金流显著背离：H1 OCF仅5,162万远低于归母2.32亿(M08=0.222)，盈利向现金转化滞后且资产/信用减值合计-1,880万；③运控子公司Infranor集团FY25仍亏-2,247万，纯机器人盈利能力待验。",
        "falsifiers": "F1：2026全年经营现金流/归母净利仍低于0.5且应收账款/存货减值大幅上升；F2：PCB/3C主轴景气回落导致主轴毛利率跌破40%或功能部件增速回落至20%以下；F3：2026年报仍不单列机器人减速器/关节收入且Infranor持续亏损。",
        "evidence_gaps": "G1：功能部件与运控两项混合分部中纯机器人收入及毛利率均UNKNOWN；G2：谐波减速器/无框电机出货量与量化在手订单未披露。",
        "inflection_verdict": "CONDITIONAL_INFLECTION_QUALITY_WATCH",
        "r04_valuation_readiness": "READY_FOR_SCENARIO_VALUATION_WITH_LIMITS",
        "r04_scenario_constraints": "RH04已触发(M08=0.222)下的强制边界：仅限按集团总量建悲/基/乐扣非情景，显式纳入主轴周期回落与营运资金占款风险；在全年M08>=0.5及年报单列机器人部件收入前，严禁设定纯机器人独立营收估值溢价或高现金转化假设。",
    },
    {
        "security_id": "SZ:301510",
        "stock_name": "固高科技",
        "anchor_period": "20260630",
        "r02_topic_id": "R02_T01",
        "knowledge_as_of": KNOWLEDGE_AS_OF,
        "product_line_separation": "已量产混合收入线：运动控制核心部件类（FY25 3.81亿/+29.44%；2026H1 3.20亿/+85.92%，占82.01%，毛利率52.90%/-3.15pp）与运动控制系统类（2026H1 5,311万/+18.87%，占13.59%，毛利率47.05%/+11.95pp），两项合计占95.60%，覆盖半导体设备、3C、高端数控与机器人等通用工控下游，纯机器人下游收入UNKNOWN；子公司分化：固高伺创H1净利3,845万、东莞固高H1净亏-449万。",
        "two_period_comparable_facts": "同报告期H1对比(2025H1 vs 2026H1)：集团总营收3.91亿(+59.77%，上年同期2.45亿)、归母净利8,374万(+170.98%，上年同期3,090万)、扣非净利7,651万(+173.88%，上年同期2,794万)、合并毛利率M04=+1.55pp；但经营现金流转负至-82.41万(-124.67%，M08=-0.010触发RH04)，期末应收账款升至3.68亿(+43.74%)。",
        "alternative_explanations": "①RH04现金流转负硬警报：H1扣非高增174%但OCF为-82万(M08=-0.010)，应收账款激增至3.68亿(接近整个H1营收)，信用减值-744万，盈利兑现质量待下半年回款验证；②通用工控与半导体/3C景气共振：运控核心部件下游广泛，不能将+85.9%增速全归机器人；③核心部件毛利率同比小降-3.15pp，面临行业价格竞争与芯片成本波动风险。",
        "falsifiers": "F1：2026全年经营现金流/归母净利仍低于0.5且应收账款占营收比持续攀升并引发大额坏账；F2：运动控制核心部件毛利率跌破50%或下半年收入增速回落至25%以下；F3：东莞固高持续亏损拖累系统类盈利。",
        "evidence_gaps": "G1：运动控制核心部件与系统中机器人下游占比与金额均UNKNOWN；G2：未披露量化在手订单金额。",
        "inflection_verdict": "CONDITIONAL_INFLECTION_QUALITY_WATCH",
        "r04_valuation_readiness": "READY_FOR_SCENARIO_VALUATION_WITH_LIMITS",
        "r04_scenario_constraints": "RH04已触发(M08=-0.010、OCF转负)下的强制边界：仅限按集团总量建悲/基/乐扣非情景，显式纳入应收占款与核心部件毛利率波动；在全年M08>=0.5及单列机器人下游占比前，严禁假设高现金转化率或给予纯机器人独立估值溢价。",
    },
    {
        "security_id": "SZ:300748",
        "stock_name": "金力永磁",
        "anchor_period": "20260630",
        "r02_topic_id": "R02_T01",
        "knowledge_as_of": KNOWLEDGE_AS_OF,
        "product_line_separation": "已量产混合下游线：机器人及工业伺服电机（FY25 3.00亿/+45.19%，占3.89%；2026H1 2.61亿/+96.40%，占5.61%，混含工业伺服电机，纯机器人金额UNKNOWN）；早期定点/小批量线：获国际知名科技公司具身机器人电机转子项目定点，推进量产准备并已有小批量交付（转子自动化产线已建成，纯具身收入UNKNOWN）；非机器人主业：新能源汽车(H1 22.28亿/+33.04%)、变频空调(9.56亿)、风电(2.50亿)，三项合计34.34亿、占总营收约73.87%，其余约20.52%属3C/轨交/节能电梯等其他板块（混合板块之外余额合计占约94.39%）。",
        "two_period_comparable_facts": "同报告期H1对比(2025H1 vs 2026H1)：集团总营收46.49亿(+32.57%，上年同期35.07亿)、归母净利4.62亿(+51.58%)、扣非净利3.99亿(+70.31%，上年同期2.34亿)、合并毛利率M04=+5.34pp；经营现金流12.06亿(上年同期-5.49亿，M08=2.609优异，0项RH触发，保留上游R01记录的RH02存货异常规则待判状态)；合同负债1.56亿(较年初+82.68%)。",
        "alternative_explanations": "①机器人占比极小且口径混合：机器人及工业伺服电机仅占H1总营收5.61%且混含工业伺服，其余约94.39%为混合板块之外的收入余额（其中已列明的新能源车/变频空调/风电合计34.34亿占73.87%），现有披露无法按板块量化利润归因，不能将集团+70.31%扣非高增归因于机器人拐点；②稀土原材料价格与汇率波动风险直接左右毛利率与盈利；③纯具身机器人电机转子仍处定点量产准备与小批量交付阶段，独立收入与利润贡献不可验证，且上游RH02待判状态尚未解除。",
        "falsifiers": "F1：机器人及工业伺服电机增速回落至30%以下或纯具身转子长期停留在小批量未见放量；F2：稀土价格剧烈下跌或新能源车磁材竞争加剧导致集团毛利率回吐超3pp；F3：包头三期2万吨产能释放期出现产能利用率下滑。",
        "evidence_gaps": "G1：纯具身机器人电机转子收入金额、毛利率及定点订单量均UNKNOWN；G2：机器人及工业伺服电机板块独立毛利率未披露；G3：转子产线与期末在建工程余额归属UNKNOWN。",
        "inflection_verdict": "PARTIAL_INFLECTION_MIXED_SCOPE",
        "r04_valuation_readiness": "READY_FOR_SCENARIO_VALUATION_WITH_LIMITS",
        "r04_scenario_constraints": "可用情景：对照双环传动范式按集团总量建悲/基/乐扣非情景，显式纳入稀土价格与新能源车主业周期波动；待证/禁入假设：纯具身转子收入UNKNOWN且混合占比仅5.61%，严禁为具身机器人业务单独赋营收基数或高倍数估值溢价。",
    },
]


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def read_lf_bytes(p: pathlib.Path) -> bytes:
    return p.read_bytes().replace(b"\r\n", b"\n")


def write_lf_text(p: pathlib.Path, s: str) -> None:
    p.write_bytes(s.replace("\r\n", "\n").encode("utf-8"))


def write_lf_csv(p: pathlib.Path, cols: list[str], rows: list[dict]) -> None:
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=cols, lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    p.write_bytes(buf.getvalue().encode("utf-8"))


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    disp_cols = ["batch_id", "parent_issue", "security_id", "stock_name", "anchor_period", "r02_topic_id", "inflection_verdict", "r04_valuation_readiness", "knowledge_as_of"]
    disp_rows = [{
        "batch_id": "R03_T3_BATCH_01",
        "parent_issue": "47",
        "security_id": c["security_id"],
        "stock_name": c["stock_name"],
        "anchor_period": c["anchor_period"],
        "r02_topic_id": c["r02_topic_id"],
        "inflection_verdict": c["inflection_verdict"],
        "r04_valuation_readiness": c["r04_valuation_readiness"],
        "knowledge_as_of": KNOWLEDGE_AS_OF,
    } for c in CASES]

    write_lf_csv(OUT_DIR / "inflection_batch_dispatch.csv", disp_cols, disp_rows)
    write_lf_csv(OUT_DIR / "inflection_cases.csv", list(CASES[0].keys()), CASES)

    ce_md = f"""# R03 拐点与反证深度审查（TIER_3 新晋 3 家：昊志机电 / 固高科技 / 金力永磁）

- **生成时间**：`{FIXED_NOW}` ｜ **知识截止日**：`{KNOWLEDGE_AS_OF}` ｜ **锚定期**：全部 `20260630`（H1）
- **行业对照**：`R02_T01`（机器人核心零部件与运控）
- **R03 结论**：3 家均带明确限制条款进入 **`READY_FOR_SCENARIO_VALUATION_WITH_LIMITS`**（无 1 家无条件放行；昊志机电与固高科技强制挂钩 `RH04` 现金流红线，金力永磁强制标注 `5.61%` 混合占比与稀土主业周期）。

1. **昊志机电 (`SZ:300503`)**：H1 扣非 `+390.85%`、功能部件 `+78.25%`，但主轴占 70% 且 `RH04`（`M08=0.222`）触发，须在 R04 显式纳入主轴周期回调与回款压力。
2. **固高科技 (`SZ:301510`)**：H1 扣非 `+173.88%`、运控核心部件 `+85.92%`，但 `RH04`（`M08=-0.010`、OCF `-82 万`、应收 `3.68 亿`）触发且通用工控/机器人未拆，须在 R04 禁用高现金转化率假设。
3. **金力永磁 (`SZ:300748`)**：0 项 RH 触发（保留上游 `RH02` 待判状态）、H1 扣非 `+70.31%`、OCF `12.06 亿`、机器人及工业伺服电机 `2.61 亿 (+96.40%)` 且获国际大厂具身转子定点/量产准备/小批量，但该混合板块占比仅 `5.61%`（新能源车/变频空调/风电合计 `34.34 亿` 占 `73.87%`，其余约 `94.39%` 属混合板块外余额，现有证据无法据此量化利润归因），对照双环传动按集团总量建情景。
"""
    write_lf_text(OUT_DIR / "counter_evidence.md", ce_md)

    ho_md = f"""# R03 交接摘要（TIER_3 新晋 3 家）

- **生成时间**：`{FIXED_NOW}` ｜ **范围**：昊志机电、固高科技、金力永磁（3 家全部 `READY_FOR_SCENARIO_VALUATION_WITH_LIMITS`，0 家 `HOLD`）。
- 本包为 `SELF_CHECK`，不放行 R04，不触碰 `#53`（保持 `OPEN`）；须经 Codex 独立验收后方推进 R04 同日（`2026-10-23`）情景估值。
"""
    write_lf_text(OUT_DIR / "handoff.md", ho_md)

    deliverables = [
        "runs/issues/R03/tier3_3co/inflection_batch_dispatch.csv",
        "runs/issues/R03/tier3_3co/inflection_cases.csv",
        "runs/issues/R03/tier3_3co/counter_evidence.md",
        "runs/issues/R03/tier3_3co/handoff.md",
    ]
    inputs_meta = [{"path": p, "bytes": len(read_lf_bytes(ROOT / p)), "sha256": sha256_bytes(read_lf_bytes(ROOT / p))} for p in INPUT_PATHS]
    deliv_meta = [{"path": p, "bytes": len((ROOT / p).read_bytes()), "sha256": sha256_bytes((ROOT / p).read_bytes())} for p in deliverables]
    root_digest = sha256_bytes("\n".join(f"{d['path']}:{d['sha256']}" for d in sorted(deliv_meta, key=lambda x: x["path"])).encode("utf-8"))
    manifest = {
        "issue_key": "R03_TIER3_3CO",
        "parent_issue_number": 47,
        "fixed_now": FIXED_NOW,
        "knowledge_as_of": KNOWLEDGE_AS_OF,
        "inputs": inputs_meta,
        "deliverables": deliv_meta,
        "manifest_root_digest": root_digest,
    }
    write_lf_text(OUT_DIR / "manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
    review = {
        "issue_key": "R03_TIER3_3CO",
        "parent_issue_number": 47,
        "generated_at": FIXED_NOW,
        "knowledge_as_of": KNOWLEDGE_AS_OF,
        "review_nature": "SELF_CHECK",
        "decision": "SELF_CHECK_PASS_WITH_LIMITS",
        "companies_count": 3,
        "ready_for_r04": 3,
        "held_out": 0,
        "R04_released": False,
        "issue_53_touched": False,
        "issue_53_status": "OPEN",
        "manifest_root_digest": root_digest,
    }
    write_lf_text(OUT_DIR / "review.json", json.dumps(review, ensure_ascii=False, indent=2) + "\n")
    print(f"R03_TIER3_3CO built: 3 companies (READY=3, HOLD=0) | root={root_digest[:12]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
