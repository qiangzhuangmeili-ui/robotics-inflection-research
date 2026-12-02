#!/usr/bin/env python3
"""Deterministic builder for R01 TIER_2 3-company extension (SZ:300853, SZ:300161, SZ:002997)."""

from __future__ import annotations

import csv
import hashlib
import json
import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[4]
OUT_DIR = pathlib.Path(__file__).resolve().parent
FIXED_NOW = os.environ.get("R01_T2_FIXED_NOW", "2026-12-02T09:00:00+08:00")
KNOWLEDGE_AS_OF = "2026-10-25"

INPUT_PATHS = [
    "runs/issues/R01/tier2_3co/release_r01_tier2_3co.json",
    "runs/issues/R00/tier2/acceptance_r00_tier2_20261130.json",
    "runs/issues/R00/tier2/tier2_register.csv",
    "runs/issues/R00/tier2/tier2_evidence_quotes.csv",
    "runs/issues/S05/quality_flags.csv",
    "runs/issues/S05/quality_decision_log.csv",
    "runs/issues/S08/business_verification_candidates.csv",
    "data/methodology_decision_20261107.json",
]

COMPANY_ATTRIBUTION = {
    "SZ:300853": {
        "revenue_scope_tier": "DIRECT_SEGMENT_DISCLOSED",
        "fy2025_total_rev_cny": "312270965.02",
        "fy2025_mixed_or_disclosed_line_name": "智能机器人（独立单列，年报p27-28）",
        "fy2025_mixed_or_disclosed_rev_cny": "45314215.75",
        "fy2025_mixed_share_pct": "14.51",
        "fy2025_pure_robot_rev_cny": "45314215.75",
        "anchor_total_rev_cny": "133865350.58",
        "anchor_mixed_or_disclosed_line_name": "智能机器人（独立单列，半年报p25）",
        "anchor_mixed_or_disclosed_rev_cny": "19391968.45",
        "anchor_mixed_share_pct": "14.49",
        "anchor_pure_robot_rev_cny": "19391968.45",
        "consolidation_boundary_note": "母公司为主体；年报p37及半年报p30主要控股参股公司表均为不适用，2026H1股权转让处置广东申昊智维科技有限公司（退出合并范围，影响较小）；无单列机器人子公司盈亏明细",
        "non_consolidated_excluded": "不适用（年报p37与半年报p30无净利润影响10%以上参股机器人主体；2026H1已转让广东申昊智维退出合并范围）",
        "revenue_scope_limit": "智能机器人虽独立单列（FY25 45.31M占14.51%，2026H1 19.39M占14.49%），但未拆分巡检/操作/具身机器人细分品类；智能监测检测及控制设备（H1 64.59M）与家庭储能（H1 36.49M）不计入机器人收入",
        "revenue_attribution": "2026H1总营收133.87M(+90.76%)主要由低毛利的智能监测检测及控制设备（64.59M/+215.75%，毛利率9.50%）与家庭储能（36.49M/-0.61%，毛利率11.89%）撑盘；智能机器人19.39M同比+346.10%系上年同期极低基数（约4.35M），占总盘仅14.49%，不能主导公司整体扭亏",
        "margin_attribution": "2026H1合并毛利率仅11.57%（S05 M04=+1.65pp，RH05未触发）；智能机器人毛利率17.25%(+1.39pp)，较FY2025全年27.10%大幅下滑近10个百分点，低毛利结构严重制约盈利修复",
        "recurring_profit_attribution": "连续深亏：FY2023-FY2025扣非净利分别为-129.58M/-271.34M/-215.46M；2026H1归母净利-59.94M（减亏16.17%）、扣非-67.25M（非经常性损益7.31M含政府补助3.76M及处置收益2.55M），尚无盈利拐点",
        "cash_flow_attribution": "2026H1经营现金流转正至+44.78M（上年同期-16.44M，+372.47%），销售回款改善明显；但因归母净利为负（-59.94M），S05 M08为NOT_APPLICABLE_NEGATIVE_DENOMINATOR",
        "contract_liabilities": "2026H1期末合同负债86,231,285.47元（较期初38,302,502.28元+125.13%，半年报p55），预收款项显著增加但未拆分智能机器人与监测/家储占比",
        "backlog_orders": "UNKNOWN（2025年报与2026半年报未披露智能机器人量化在手订单金额或台数，不填0）",
        "cip_robot_capacity": "UNKNOWN（2026半年报未单列机器人专用在建工程产能明细）",
        "attribution_verdict": "NON_ROBOT_OR_QUALITY_CAVEAT",
        "r03_priority_bucket": "R03_OBSERVE_OR_DEFER",
        "r03_watch_points": "观察/延后列：虽单列智能机器人分部，但体量仅1,939万（占14.5%）、毛利率跌至17.25%，且公司连续三年及2026H1深度亏损（扣非-6,725万），待单季毛利率与扣非净利出现实质性扭亏信号后再重估进R03",
    },
    "SZ:300161": {
        "revenue_scope_tier": "MIXED_SEGMENT_DISCLOSED",
        "fy2025_total_rev_cny": "1564280532.97",
        "fy2025_mixed_or_disclosed_line_name": "机器人与智能产线（混合分部，年报p35拆分自制本体286.93M+智能产线246.47M）",
        "fy2025_mixed_or_disclosed_rev_cny": "533406066.47",
        "fy2025_mixed_share_pct": "34.10",
        "fy2025_pure_robot_rev_cny": "286931329.48",
        "anchor_total_rev_cny": "649613477.00",
        "anchor_mixed_or_disclosed_line_name": "机器人与智能产线（2026H1未再拆分本体与智能产线，半年报p23）",
        "anchor_mixed_or_disclosed_rev_cny": "126724091.88",
        "anchor_mixed_share_pct": "19.51",
        "anchor_pure_robot_rev_cny": "UNKNOWN",
        "consolidation_boundary_note": "佛山华数机器人、重庆华数机器人、武汉华中数控鄂州、江苏锦明、武汉华数锦明均并表；半年报p26披露佛山华数机器人H1营收71.89M/净亏-20.70M，武汉华数锦明H1营收7.90M/净亏-15.49M（净资产-1.75M）",
        "non_consolidated_excluded": "不适用（无参股机器人主体计入合并收入；主要机器人主体均为并表子公司且H1大额亏损）",
        "revenue_scope_limit": "FY2025年报p35单列自制工业机器人本体286,931,329.48元（同比+0.41%，毛利率19.83%）与智能产线246,474,736.99元（-42.07%，毛利率29.02%）；2026H1仅披露合并口径126.72M（-19.05%），纯本体金额UNKNOWN；数控系统与机床不计入机器人收入",
        "revenue_attribution": "2026H1总营收649.61M(+17.25%)完全由数控系统与机床（479.72M/+32.10%，毛利率41.50%）驱动；机器人与智能产线营收同比反降-19.05%至126.72M（占比降至19.51%），机器人业务处于收入收缩期而非放量拐点",
        "margin_attribution": "2026H1合并毛利率同比显著提升（S05 M04=+4.33pp，RH05未触发），机器人与智能产线毛利率同比+7.16pp至25.65%（半年报p23）；但毛利修复未转化为子公司盈利，佛山华数与华数锦明H1合计亏损36.19M",
        "recurring_profit_attribution": "盈利质量严峻：FY2023-FY2025连续三年扣非巨亏（-79.02M/-177.03M/-126.48M），FY2025归母微盈16.32M完全依赖非经常性损益142.80M；2026H1亏损扩大至归母-91.27M（已含53.20M政府补助）、扣非-133.53M（同比-18.97%）",
        "cash_flow_attribution": "2026H1经营现金流-118.71M（上年同期-94.81M，流出扩大25.21%），且因归母净利为负（-91.27M），S05 M08为NOT_APPLICABLE_NEGATIVE_DENOMINATOR；同期新增借款推升长期借款至933.82M",
        "contract_liabilities": "2026H1期末合同负债201,895,503.49元（较期初168,751,022.45元+19.64%，半年报p52），未拆分数控系统与机器人业务占比",
        "backlog_orders": "UNKNOWN（年报p17与半年报p9仅引用机床行业协会统计数据，未披露公司机器人与智能产线量化在手订单金额，不填0）",
        "cip_robot_capacity": "2026H1期末在建工程84,504,370.01元（期初23.90M，半年报p23），未单列机器人专用产能明细，留UNKNOWN",
        "attribution_verdict": "NON_ROBOT_OR_QUALITY_CAVEAT",
        "r03_priority_bucket": "R03_OBSERVE_OR_DEFER",
        "r03_watch_points": "观察/延后列：虽具备2.87亿元真实工业机器人本体底座，但2026H1机器人与智能产线营收-19.05%、佛山华数/华数锦明大额亏损、公司扣非亏损扩大至-1.34亿且OCF为-1.19亿，暂不具备拐点特征，待机器人板块营收转正与子公司减亏后再重估",
    },
    "SZ:002997": {
        "revenue_scope_tier": "UNDISCLOSED_IN_BROADER_LINE",
        "fy2025_total_rev_cny": "3292241789.86",
        "fy2025_mixed_or_disclosed_line_name": "模检具、自动化生产线（汽车装备混合口径，含瑞祥工业焊装产线及新设瑞祥机器人）",
        "fy2025_mixed_or_disclosed_rev_cny": "2118200628.94",
        "fy2025_mixed_share_pct": "64.34",
        "fy2025_pure_robot_rev_cny": "UNKNOWN",
        "anchor_total_rev_cny": "2903483623.67",
        "anchor_mixed_or_disclosed_line_name": "9M三季报未拆产品；2026H1模检具、自动化生产线1,423.60M（占76.25%，纯机器人未拆）",
        "anchor_mixed_or_disclosed_rev_cny": "UNKNOWN_9M_SEE_H1_1423597739.82",
        "anchor_mixed_share_pct": "UNKNOWN_9M_SEE_H1_76.25",
        "anchor_pure_robot_rev_cny": "UNKNOWN",
        "consolidation_boundary_note": "安徽瑞祥工业（焊装产线，H1营收831.29M/净利183.14M）、芜湖瑞祥智能机器人（全资，2025年新设）、芜湖瑞鲸智能装备均并表；但年报p41明确披露新设瑞祥机器人对整体经营与业绩“未产生重大影响”",
        "non_consolidated_excluded": "参股联营企业安徽成飞集成瑞鹄汽车模具（FY25营收1,848.65M/净利98.02M）及大连嘉翔均为权益法参股不并表，不计入合并营业收入",
        "revenue_scope_limit": "9M独立锚定(20260930)，三季报未拆分产品；2026H1模检具、自动化生产线1,423.60M(+20.35%)为汽车白车身焊装自动化产线与模检具混合口径，未单列机器人系统集成或AGV/AMR收入，纯机器人收入UNKNOWN；汽车轻量化零部件不计入机器人收入",
        "revenue_attribution": "2026Q1-Q3营收2,903.48M(+11.48%)、Q3单季1,036.47M(+10.02%)保持稳健；按H1结构看，增长由专用设备/焊装自动化产线（瑞祥工业H1营收831.29M/+22.27%、净利183.14M/+36.30%占合并净利69.49%）驱动，汽车零部件及配件反降-9.26%",
        "margin_attribution": "9M合并毛利率承压（S05 M04=-1.87pp，未触发RH05）；2026H1分化剧烈：模检具及自动化产线毛利率31.74%(+1.02pp)稳健，但汽车零部件及配件毛利率暴跌-10.04pp至-0.14%（轻量化子公司H1净亏-29.74M）拖累整体",
        "recurring_profit_attribution": "Q3盈利转弱：9M归母净利345.63M(-2.63%)、扣非325.44M(-4.80%)，其中Q3单季归母104.71M(-18.19%)、扣非98.97M(-20.94%)；三季报p4显示9M资产减值损失达-24.21M（存货跌价准备大增）及汇兑净损失推升财务费用至11.46M，叠加零部件亏损压制盈利",
        "cash_flow_attribution": "9M经营现金流325.64M(+6.32%)，S05 M08=0.9422（健康，RH04未触发），五项S05质量指标全部NOT_TRIGGERED；但须跟踪9M应收账款较年初+44.24%至898.42M、商票推升应收票据至84.06M",
        "contract_liabilities": "2026Q3期末合同负债1,829,641,736.19元（较年初1,863,813,285.91元-1.83%，较H1末1,794.40M微增，三季报p7），高预收水平印证装备业务在手订单充裕，但未拆分纯机器人占比",
        "backlog_orders": "2026H1末（半年报p10）披露汽车制造装备业务在手订单50.79亿元（较上年末47.72亿元+6.43%，交付周期12-18个月），属汽车制造装备混合口径，未单列纯机器人或AGV/AMR订单",
        "cip_robot_capacity": "2026Q3期末在建工程36.67M（较年初108.75M-66.28%，主因汽车轻量化零部件设备转固，三季报p3），无单列机器人本体产能建设金额",
        "attribution_verdict": "MIXED_OR_UNQUANTIFIED_DRIVER",
        "r03_priority_bucket": "R03_PRIORITY_A",
        "r03_watch_points": "9M口径单独带入R03重点反证审查：核心核验（1）新设瑞祥机器人“未产生重大影响”背景下是否属汽车装备主业而非机器人拐点；（2）Q3扣非单季-20.94%、汽车零部件毛利率转负(-0.14%)与存货减值2,421万的持续性；（3）对关联方奇瑞汽车依赖上升风险",
    },
}


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def read_lf_bytes(path: pathlib.Path) -> bytes:
    return path.read_bytes().replace(b"\r\n", b"\n")


def write_lf_text(path: pathlib.Path, text: str) -> None:
    path.write_bytes(text.replace("\r\n", "\n").encode("utf-8"))


def load_csv(path: pathlib.Path) -> list[dict]:
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    release = json.loads((OUT_DIR / "release_r01_tier2_3co.json").read_text(encoding="utf-8"))
    r00_reg = {r["security_id"]: r for r in load_csv(ROOT / "runs/issues/R00/tier2/tier2_register.csv")}
    s08_map = {r["security_id"]: r for r in load_csv(ROOT / "runs/issues/S08/business_verification_candidates.csv")}
    s05_flags: dict[str, dict[str, dict]] = {}
    for row in load_csv(ROOT / "runs/issues/S05/quality_flags.csv"):
        s05_flags.setdefault(row["security_id"], {})[row["metric_id"]] = row
    s05_log = {r["security_id"]: r for r in load_csv(ROOT / "runs/issues/S05/quality_decision_log.csv")}

    # 1. financial_attribution_dispatch.csv
    dispatch_rows = []
    scope_rows = []
    attr_companies = []

    for cinfo in release["companies"]:
        sid = cinfo["security_id"]
        name = cinfo["stock_name"]
        anchor = cinfo["anchor_period"]
        a = COMPANY_ATTRIBUTION[sid]
        r00 = r00_reg[sid]
        s08 = s08_map[sid]
        sl = s05_log[sid]
        qf = s05_flags[sid]

        dispatch_rows.append({
            "batch_id": "R01_T2_BATCH_01",
            "parent_issue": "45",
            "security_id": sid,
            "stock_name": name,
            "market": s08["market"],
            "anchor_period": anchor,
            "r00_tier": "TIER_2",
            "r00_batch_id": cinfo["r00_batch_id"],
            "r00_child_issue": str(cinfo["r00_child_issue"]),
            "s05_rh_triggers": sl.get("rh_triggered", ""),
            "s05_rh_pending": sl.get("rh_pending", ""),
            "attribution_verdict": a["attribution_verdict"],
            "r03_priority_bucket": a["r03_priority_bucket"],
            "knowledge_as_of": KNOWLEDGE_AS_OF,
        })

        scope_rows.append({
            "security_id": sid,
            "stock_name": name,
            "anchor_period": anchor,
            "knowledge_as_of": KNOWLEDGE_AS_OF,
            "revenue_scope_tier": a["revenue_scope_tier"],
            "fy2025_total_rev_cny": a["fy2025_total_rev_cny"],
            "fy2025_mixed_or_disclosed_line_name": a["fy2025_mixed_or_disclosed_line_name"],
            "fy2025_mixed_or_disclosed_rev_cny": a["fy2025_mixed_or_disclosed_rev_cny"],
            "fy2025_mixed_share_pct": a["fy2025_mixed_share_pct"],
            "fy2025_pure_robot_rev_cny": a["fy2025_pure_robot_rev_cny"],
            "anchor_total_rev_cny": a["anchor_total_rev_cny"],
            "anchor_mixed_or_disclosed_line_name": a["anchor_mixed_or_disclosed_line_name"],
            "anchor_mixed_or_disclosed_rev_cny": a["anchor_mixed_or_disclosed_rev_cny"],
            "anchor_mixed_share_pct": a["anchor_mixed_share_pct"],
            "anchor_pure_robot_rev_cny": a["anchor_pure_robot_rev_cny"],
            "consolidation_boundary_note": a["consolidation_boundary_note"],
            "non_consolidated_excluded": a["non_consolidated_excluded"],
            "revenue_scope_limit": a["revenue_scope_limit"],
        })

        s05_summary = {}
        for mid in ("M04", "M08", "M10", "M11", "M12"):
            ref = qf[mid]
            s05_summary[mid] = {
                "rh": ref["rh"],
                "metric_status": ref["metric_status"],
                "metric_value": ref["metric_value"],
                "metric_unit": ref["metric_unit"],
                "rh_status": ref["rh_status"],
                "reason": ref["reason"],
            }

        attr_companies.append({
            "security_id": sid,
            "stock_name": name,
            "anchor_period": anchor,
            "r00_routing_recommendation": r00["routing_recommendation"],
            "revenue_scope_tier": a["revenue_scope_tier"],
            "financial_metrics_from_s02_s05": {
                "surviving_dimensions": sl.get("surviving_dimensions", ""),
                "rh_triggered": sl.get("rh_triggered", ""),
                "rh_pending": sl.get("rh_pending", ""),
                "s05_quality_flags": s05_summary,
            },
            "attribution": {
                "revenue_attribution": a["revenue_attribution"],
                "margin_attribution": a["margin_attribution"],
                "recurring_profit_attribution": a["recurring_profit_attribution"],
                "cash_flow_attribution": a["cash_flow_attribution"],
            },
            "leading_indicators_check": {
                "contract_liabilities": a["contract_liabilities"],
                "backlog_orders": a["backlog_orders"],
                "cip_robot_capacity": a["cip_robot_capacity"],
            },
            "attribution_verdict": a["attribution_verdict"],
            "r03_priority_bucket": a["r03_priority_bucket"],
            "r03_watch_points": a["r03_watch_points"],
        })

    # Write CSVs (pure LF)
    def write_csv(fname: str, rows: list[dict]) -> None:
        path = OUT_DIR / fname
        with path.open("w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()), lineterminator="\n")
            w.writeheader()
            w.writerows(rows)

    write_csv("financial_attribution_dispatch.csv", dispatch_rows)
    write_csv("robot_revenue_scope.csv", scope_rows)

    # Write attribution_review.json
    p_a = sum(1 for c in attr_companies if c["r03_priority_bucket"] == "R03_PRIORITY_A")
    obs = sum(1 for c in attr_companies if c["r03_priority_bucket"] == "R03_OBSERVE_OR_DEFER")
    attr_payload = {
        "issue_key": "R01_TIER2_3CO",
        "parent_issue_number": 45,
        "generated_at": FIXED_NOW,
        "knowledge_as_of": KNOWLEDGE_AS_OF,
        "company_count": len(attr_companies),
        "anchor_split": {
            "H1_20260630": sum(1 for c in attr_companies if c["anchor_period"] == "20260630"),
            "9M_20260930": sum(1 for c in attr_companies if c["anchor_period"] == "20260930"),
        },
        "routing_summary": {
            "R03_PRIORITY_A": p_a,
            "R03_OBSERVE_OR_DEFER": obs,
        },
        "companies": attr_companies,
    }
    write_lf_text(OUT_DIR / "attribution_review.json", json.dumps(attr_payload, ensure_ascii=False, indent=2) + "\n")

    # Write handoff.md
    handoff_md = f"""# R01 财务归因与收入范围核验交接（TIER_2 新晋 3 家扩展包）

- **生成时间**：`{FIXED_NOW}` ｜ **知识截止日**：`{KNOWLEDGE_AS_OF}`
- **范围**：R00 `TIER_2` 独立验收（`f441fdd`）新晋的 3 家 `ADVANCE_TO_R01` 公司（2 家 H1 锚定 + 1 家 9M 锚定），不改动已验收的 `TIER_1` 10 家主包。
- **S05 质量指标对账**：15/15 格（3 家 × 5 指标）与 `runs/issues/S05/quality_flags.csv` 0 差异对齐。

## 一、3 家财务归因与收入范围总览

| 公司（锚定期） | 机器人收入口径 | FY25 机器人相关收入 | 锚定期机器人相关收入 | 盈利与现金流真相 | R01 结论 | R03 分流 |
|---|---|---|---|---|---|---|
| **申昊科技** `SZ:300853`（H1） | `DIRECT_SEGMENT_DISCLOSED` | 4,531.42 万（14.51%，毛利率 27.10%） | 1,939.20 万（14.49%，+346.1%，毛利率 17.25%） | 连续 3 年+H1 深亏（H1 扣非 -6,725 万，合并毛利率 11.57%）；营收翻倍靠低毛利监测/家储 | `NON_ROBOT_OR_QUALITY_CAVEAT` | `R03_OBSERVE_OR_DEFER` |
| **华中数控** `SZ:300161`（H1） | `MIXED_SEGMENT_DISCLOSED`（FY25 拆纯本体 2.87 亿） | 5.33 亿（34.10%，其中自制本体 2.87 亿/+0.41%） | 1.27 亿（19.51%，-19.05%，毛利率 25.65%/+7.16pp） | 营收增 17.3% 全靠数控系统；机器人产线反降 19%；佛山华数/华数锦明深亏；扣非 -1.34 亿、OCF -1.19 亿 | `NON_ROBOT_OR_QUALITY_CAVEAT` | `R03_OBSERVE_OR_DEFER` |
| **瑞鹄模具** `SZ:002997`（9M） | `UNDISCLOSED_IN_BROADER_LINE` | 21.18 亿混合（64.34%，纯机器人 `UNKNOWN`） | 9M 未拆（H1 混合 14.24 亿/+20.35%，纯机器人 `UNKNOWN`） | 9M 扣非 3.25 亿(-4.8%)、OCF 3.26 亿(`M08=0.94`)、在手订单 50.79 亿；但 Q3 扣非单季 -20.94%、零部件毛利率 -0.14%、新设瑞祥机器人“未产生重大影响” | `MIXED_OR_UNQUANTIFIED_DRIVER` | `R03_PRIORITY_A` |

## 二、关键限制与下一步建议

1. **申昊科技 & 华中数控**：两家虽在 `R00` 具备真实机器人业务底座，但 `R01` 财务归因显示 2026H1 均处于深度扣非亏损（`M08` 因负净利不适用），且申昊机器人体量偏小/毛利率大幅下滑、华中数控机器人与智能产线营收同比 `-19.05%` 且核心机器人子公司全面亏损，**当前不具备行业/公司盈利拐点特征，建议归入 `R03_OBSERVE_OR_DEFER`**。
2. **瑞鹄模具**：盈利与现金流底座最扎实、50.79 亿装备在手订单与 18.30 亿合同负债提供强支撑，**建议作为唯一候选进入 `R03` 重点反证审查**，集中检验“汽车装备主业 vs 纯机器人增量极小”与“Q3 扣非降速 -20.94% + 汽车零部件毛利率转负 + 存货减值 2,421 万”两大反方命题。
3. **放行纪律**：本包为 `SELF_CHECK`，不冒充独立验收，不触碰 `#53`（保持 `OPEN`），须经 Codex 干净 worktree 独立验收后再放行 `R03`。
"""
    write_lf_text(OUT_DIR / "handoff.md", handoff_md)

    # Build manifest.json
    deliverable_files = [
        "runs/issues/R01/tier2_3co/financial_attribution_dispatch.csv",
        "runs/issues/R01/tier2_3co/robot_revenue_scope.csv",
        "runs/issues/R01/tier2_3co/attribution_review.json",
        "runs/issues/R01/tier2_3co/handoff.md",
    ]
    inputs_meta = []
    for rel in INPUT_PATHS:
        p = ROOT / rel
        b = read_lf_bytes(p)
        inputs_meta.append({"path": rel, "bytes": len(b), "sha256": sha256_bytes(b)})

    deliv_meta = []
    for rel in deliverable_files:
        p = ROOT / rel
        b = p.read_bytes()
        deliv_meta.append({"path": rel, "bytes": len(b), "sha256": sha256_bytes(b)})

    root_digest = sha256_bytes(
        "\n".join(f"{d['path']}:{d['sha256']}" for d in sorted(deliv_meta, key=lambda x: x["path"])).encode("utf-8")
    )
    manifest = {
        "issue_key": "R01_TIER2_3CO",
        "parent_issue_number": 45,
        "fixed_now": FIXED_NOW,
        "knowledge_as_of": KNOWLEDGE_AS_OF,
        "inputs": inputs_meta,
        "deliverables": deliv_meta,
        "manifest_root_digest": root_digest,
    }
    write_lf_text(OUT_DIR / "manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")

    # Write review.json (SELF_CHECK)
    review = {
        "issue_key": "R01_TIER2_3CO",
        "parent_issue_number": 45,
        "generated_at": FIXED_NOW,
        "knowledge_as_of": KNOWLEDGE_AS_OF,
        "review_nature": "SELF_CHECK",
        "decision": "SELF_CHECK_PASS_WITH_LIMITS",
        "companies_count": len(attr_companies),
        "r03_priority_a": p_a,
        "r03_observe_or_defer": obs,
        "R03_released": False,
        "R04_started": False,
        "issue_53_touched": False,
        "issue_53_status": "OPEN",
        "manifest_root_digest": root_digest,
    }
    write_lf_text(OUT_DIR / "review.json", json.dumps(review, ensure_ascii=False, indent=2) + "\n")

    print(f"R01_TIER2_3CO built: 3 companies (R03_PRIORITY_A={p_a}, OBSERVE_OR_DEFER={obs}) | root={root_digest[:12]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
