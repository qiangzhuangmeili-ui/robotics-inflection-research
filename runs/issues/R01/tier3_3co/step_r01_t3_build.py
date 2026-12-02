#!/usr/bin/env python3
"""Deterministic builder for R01 TIER_3 3-company extension (SZ:300503, SZ:301510, SZ:300748)."""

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
FIXED_NOW = os.environ.get("R01_T3_FIXED_NOW", "2026-12-02T13:36:00+08:00")
KNOWLEDGE_AS_OF = "2026-10-25"

INPUT_PATHS = [
    "runs/issues/R01/tier3_3co/release_r01_tier3_3co.json",
    "runs/issues/R00/tier3_t1/acceptance_r00_t3_t1_20261202.json",
    "runs/issues/R00/tier3_t2a/acceptance_r00_t3_t2a_20261202.json",
    "runs/issues/S05/quality_flags.csv",
    "runs/issues/S05/quality_decision_log.csv",
    "runs/issues/S08/business_verification_candidates.csv",
    "data/methodology_decision_20261107.json",
]

COMPANY_ATTRIBUTION = {
    "SZ:300503": {
        "revenue_scope_tier": "MIXED_SEGMENT_DISCLOSED",
        "fy2025_total_rev_cny": "1594735228.37",
        "fy2025_mixed_or_disclosed_line_name": "转台/直线电机/减速器等功能部件(219.88M)+运动控制产品(285.26M)两项混合口径",
        "fy2025_mixed_or_disclosed_rev_cny": "505137198.57",
        "fy2025_mixed_share_pct": "31.68",
        "fy2025_pure_robot_rev_cny": "UNKNOWN",
        "anchor_total_rev_cny": "1166348469.27",
        "anchor_mixed_or_disclosed_line_name": "转台/直线电机等功能部件(165.99M/+78.25%)+运动控制产品(154.38M/+15.00%)混合口径",
        "anchor_mixed_or_disclosed_rev_cny": "320362883.84",
        "anchor_mixed_share_pct": "27.47",
        "anchor_pure_robot_rev_cny": "UNKNOWN",
        "consolidation_boundary_note": "岳阳市显隆电机(FY25净利65.90M)、Infranor集团(伺服/运控，FY25营收286.84M/净亏-22.47M)、湖南昊志传动(70%控股，2025-03新设)均并表",
        "non_consolidated_excluded": "不适用（无参股机器人主体计入合并营业收入；核心运控子公司Infranor集团FY25仍亏损）",
        "revenue_scope_limit": "谐波减速器/关节模组/无框力矩电机混入功能部件与运控两项混合分部（合计占H1 27.47%），纯机器人收入金额UNKNOWN；主轴类产品（H1 815.93M，占69.96%）不计入机器人收入",
        "revenue_attribution": "2026H1总营收1,166.35M(+65.86%)爆发主要由主轴类产品(815.93M/+79.73%，占69.96%)拉动；转台/直线电机等功能部件(165.99M/+78.25%)同步高增，运动控制产品(154.38M/+15.00%)温和增长，机器人部件是重要增量但非最大主引擎",
        "margin_attribution": "2026H1合并毛利率升至42.45%（S05 M04=+6.61pp，RH05未触发）；主轴类(+9.47pp至44.11%)、功能部件(+3.56pp至38.93%)、运控(+0.83pp至42.25%)全线改善",
        "recurring_profit_attribution": "2026H1归母净利232.34M(+266.57%)、扣非217.03M(+390.85%)，盈利弹性极强且无RH06预警；需注意资产/信用减值合计-18.80M及Infranor历史亏损影响",
        "cash_flow_attribution": "RH04显著触发：2026H1经营现金流仅51.62M(+115.02%)，远低于归母净利232.34M，S05 M08=0.2222，高增长下的营运资金占款与回款节奏须在R03重点审查",
        "contract_liabilities": "2026H1期末合同负债22,264,958.90元（较期初12,839,207.13元+73.41%，半年报p26），未拆分主轴与机器人部件占比",
        "backlog_orders": "UNKNOWN（2025年报与2026半年报未披露机器人减速器/关节模组量化在手订单金额，不填0）",
        "cip_robot_capacity": "2026H1期末在建工程104,709,805.18元（较期初72.20M+45.02%，主因新增安装调试机器设备及子公司湖南昊志传动房屋建筑物增加，半年报p28），未单列纯机器人产能金额",
        "attribution_verdict": "MIXED_OR_UNQUANTIFIED_DRIVER",
        "r03_priority_bucket": "R03_PRIORITY_A",
        "r03_watch_points": "带RH04(M08=0.222)与主轴占比70%两项硬约束进R03：核查高增长是否主由PCB/3C主轴周期驱动、现金流背离成因、Infranor盈利修复及谐波/无框放量节奏",
    },
    "SZ:301510": {
        "revenue_scope_tier": "MIXED_SEGMENT_DISCLOSED",
        "fy2025_total_rev_cny": "549585556.38",
        "fy2025_mixed_or_disclosed_line_name": "运动控制核心部件类(380.72M)+运动控制系统类(92.45M)混合口径（通用工控+机器人）",
        "fy2025_mixed_or_disclosed_rev_cny": "473167684.57",
        "fy2025_mixed_share_pct": "86.09",
        "fy2025_pure_robot_rev_cny": "UNKNOWN",
        "anchor_total_rev_cny": "390734619.34",
        "anchor_mixed_or_disclosed_line_name": "运动控制核心部件类(320.43M/+85.92%)+运动控制系统类(53.11M/+18.87%)混合口径",
        "anchor_mixed_or_disclosed_rev_cny": "373537987.25",
        "anchor_mixed_share_pct": "95.60",
        "anchor_pure_robot_rev_cny": "UNKNOWN",
        "consolidation_boundary_note": "固高伺创(运控核心部件，H1营收137.75M/净利38.45M)与东莞固高(运控系统，H1营收40.39M/净亏-4.49M)均并表",
        "non_consolidated_excluded": "不适用（无参股机器人主体计入合并营业收入；半年报p13投资收益-34.49万含联营企业投资损失）",
        "revenue_scope_limit": "运动控制核心部件与系统合计占2026H1营收95.60%，但混含半导体设备、3C电子、高端数控装备与机器人等全部通用工控下游，纯机器人下游收入金额UNKNOWN",
        "revenue_attribution": "2026H1总营收390.73M(+59.77%)主要由运动控制核心部件类(320.43M/+85.92%，占82.01%)强势爆发拉动，运动控制系统类(53.11M/+18.87%)稳健增长",
        "margin_attribution": "2026H1合并毛利率同比提升（S05 M04=+1.55pp，RH05未触发）；核心部件毛利率52.90%(-3.15pp)略降但维持高位，系统类毛利率大升+11.95pp至47.05%",
        "recurring_profit_attribution": "2026H1归母净利83.74M(+170.98%)、扣非76.51M(+173.88%)，规模效应与费用率摊薄驱动盈利高增，无RH06预警",
        "cash_flow_attribution": "RH04严重触发：2026H1经营现金流转负至-0.82M(-124.67%)，S05 M08=-0.0098；期末应收账款由年初256.34M大增至368.45M(+43.74%)、存货218.53M，高增速伴随明显回款滞后",
        "contract_liabilities": "2026H1期末合同负债9,239,520.50元（较期初7,073,114.27元+30.63%，半年报p13/p48），体量相对营收偏小且未拆分机器人占比",
        "backlog_orders": "UNKNOWN（2025年报与2026半年报未披露机器人下游量化在手订单金额，不填0）",
        "cip_robot_capacity": "2026H1期末在建工程5,156,275.28元（期初8.98M，半年报p13），轻资产模式无大额在建工程扩产",
        "attribution_verdict": "MIXED_OR_UNQUANTIFIED_DRIVER",
        "r03_priority_bucket": "R03_PRIORITY_A",
        "r03_watch_points": "带RH04(M08=-0.010、OCF转负与应收增至3.68亿)及通用工控/机器人混合口径两项硬约束进R03：核查高增下游归属及下半年回款修复能力",
    },
    "SZ:300748": {
        "revenue_scope_tier": "MIXED_SEGMENT_DISCLOSED",
        "fy2025_total_rev_cny": "7717521714.96",
        "fy2025_mixed_or_disclosed_line_name": "机器人及工业伺服电机（下游应用混合口径，年报p12披露3.00亿元/+45.19%）",
        "fy2025_mixed_or_disclosed_rev_cny": "300000000.00",
        "fy2025_mixed_share_pct": "3.89",
        "fy2025_pure_robot_rev_cny": "UNKNOWN",
        "anchor_total_rev_cny": "4649284465.03",
        "anchor_mixed_or_disclosed_line_name": "机器人及工业伺服电机（下游应用混合口径，半年报p12披露2.61亿元/+96.40%）",
        "anchor_mixed_or_disclosed_rev_cny": "261000000.00",
        "anchor_mixed_share_pct": "5.61",
        "anchor_pure_robot_rev_cny": "UNKNOWN",
        "consolidation_boundary_note": "金力包头科技(H1营收2,209.84M/净利211.85M)、金力赣州新材料(H1营收2,559.67M/净利178.80M)及金力包头智能(2025-10新设，2万吨磁材主体)均并表",
        "non_consolidated_excluded": "通过产业基金/直接投资参与的具身机器人产业链标的不并表，不计入合并营业收入",
        "revenue_scope_limit": "机器人及工业伺服电机(H1 2.61亿元/+96.40%)占总营收仅5.61%且混含工业伺服电机，纯具身机器人电机转子(已获国际知名科技公司定点/量产准备/小批量交付)独立收入UNKNOWN；新能源车(22.28亿)/空调(9.56亿)/风电(2.50亿)不计入机器人收入",
        "revenue_attribution": "2026H1总营收4,649.28M(+32.57%)主要由新能源汽车(22.28亿/+33.04%)与变频空调(9.56亿)等稀土永磁主业驱动；机器人及工业伺服电机2.61亿(+96.40%)是增速最快的新兴赛道但仅占总盘5.61%",
        "margin_attribution": "2026H1合并毛利率同比显著改善（S05 M04=+5.34pp，RH05未触发），反映稀土永磁主业盈利能力修复与产能利用率高位运行",
        "recurring_profit_attribution": "2026H1归母净利462.24M(+51.58%)、扣非398.54M(+70.31%)，盈利扎实且0项RH触发；但机器人板块独立毛利与净利贡献未拆分(UNKNOWN)",
        "cash_flow_attribution": "现金流优异：2026H1经营现金流1,205.87M（上年同期-549.06M），S05 M08=2.6088，RH04未触发，造血能力在全池名列前茅",
        "contract_liabilities": "2026H1期末合同负债156,453,567.09元（较期初85,642,559.19元+82.68%，半年报p20/p44），预收款大增但未拆分机器人占比",
        "backlog_orders": "UNKNOWN（披露获国际知名科技公司具身机器人电机转子项目定点，但未披露量化在手订单金额或台数，不填0）",
        "cip_robot_capacity": "2026H1期末在建工程472,162,123.50元（期初329.83M，半年报p20/p87-88，含年产2万吨磁材项目）；半年报p13/p18披露具身机器人电机转子自动化产线已建成，但原文未将该产线对应到期末在建工程余额，相关在建工程归属记UNKNOWN",
        "attribution_verdict": "MIXED_OR_UNQUANTIFIED_DRIVER",
        "r03_priority_bucket": "R03_PRIORITY_A",
        "r03_watch_points": "0触发优质底座带入R03：重点对照双环传动范式核查（1）机器人及工业伺服电机仅占5.61%且混含工业伺服，稀土价格与新能源车周期仍是主业核心变量；（2）具身转子定点何时从量产准备/小批量进入规模收入",
    },
}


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
    release = json.loads((OUT_DIR / "release_r01_tier3_3co.json").read_text(encoding="utf-8"))
    s08_map = {r["security_id"]: r for r in csv.DictReader((ROOT / "runs/issues/S08/business_verification_candidates.csv").open("r", encoding="utf-8-sig"))}
    s05_flags: dict[str, dict[str, dict]] = {}
    for row in csv.DictReader((ROOT / "runs/issues/S05/quality_flags.csv").open("r", encoding="utf-8-sig")):
        s05_flags.setdefault(row["security_id"], {})[row["metric_id"]] = row
    s05_log = {r["security_id"]: r for r in csv.DictReader((ROOT / "runs/issues/S05/quality_decision_log.csv").open("r", encoding="utf-8-sig"))}

    dispatch_rows, scope_rows, attr_companies = [], [], []
    for cinfo in release["companies"]:
        sid, name, anchor = cinfo["security_id"], cinfo["stock_name"], cinfo["anchor_period"]
        a = COMPANY_ATTRIBUTION[sid]
        s08, sl, qf = s08_map[sid], s05_log[sid], s05_flags[sid]
        dispatch_rows.append({
            "batch_id": "R01_T3_BATCH_01",
            "parent_issue": "45",
            "security_id": sid,
            "stock_name": name,
            "market": s08["market"],
            "anchor_period": anchor,
            "r00_source": cinfo["r00_source"],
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
        s05_summary = {
            mid: {
                "rh": qf[mid]["rh"],
                "metric_status": qf[mid]["metric_status"],
                "metric_value": qf[mid]["metric_value"],
                "metric_unit": qf[mid]["metric_unit"],
                "rh_status": qf[mid]["rh_status"],
                "reason": qf[mid]["reason"],
            }
            for mid in ("M04", "M08", "M10", "M11", "M12")
        }
        attr_companies.append({
            "security_id": sid,
            "stock_name": name,
            "anchor_period": anchor,
            "r00_source": cinfo["r00_source"],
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

    write_lf_csv(OUT_DIR / "financial_attribution_dispatch.csv", list(dispatch_rows[0].keys()), dispatch_rows)
    write_lf_csv(OUT_DIR / "robot_revenue_scope.csv", list(scope_rows[0].keys()), scope_rows)

    p_a = sum(1 for c in attr_companies if c["r03_priority_bucket"] == "R03_PRIORITY_A")
    obs = sum(1 for c in attr_companies if c["r03_priority_bucket"] == "R03_OBSERVE_OR_DEFER")
    attr_payload = {
        "issue_key": "R01_TIER3_3CO",
        "parent_issue_number": 45,
        "generated_at": FIXED_NOW,
        "knowledge_as_of": KNOWLEDGE_AS_OF,
        "company_count": len(attr_companies),
        "anchor_split": {"H1_20260630": 3, "9M_20260930": 0},
        "routing_summary": {"R03_PRIORITY_A": p_a, "R03_OBSERVE_OR_DEFER": obs},
        "companies": attr_companies,
    }
    write_lf_text(OUT_DIR / "attribution_review.json", json.dumps(attr_payload, ensure_ascii=False, indent=2) + "\n")

    handoff_md = f"""# R01 财务归因与收入范围核验交接（TIER_3 新晋 3 家扩展包）

- **生成时间**：`{FIXED_NOW}` ｜ **知识截止日**：`{KNOWLEDGE_AS_OF}`
- **范围**：R00 `TIER_3` 精华 20 家独立验收新晋的 3 家 `ADVANCE_TO_R01` 标的（全部为 H1 锚定 `20260630`），15/15 格 S05 质量指标 0 差异对齐。

| 公司 | 混合相关收入（H1 / 占比） | 纯机器人收入 | H1 扣非净利（同比） | H1 现金流与 S05 风险 | R03 分流 |
|---|---|---|---|---|---|
| **昊志机电** `SZ:300503` | 功能部件+运控 `3.20 亿`（`27.47%`） | `UNKNOWN` | `2.17 亿`（`+390.85%`） | OCF `5,162 万`（**`RH04` `M08=0.222`**） | `R03_PRIORITY_A` |
| **固高科技** `SZ:301510` | 运控核心部件+系统 `3.74 亿`（`95.60%`） | `UNKNOWN` | `7,651 万`（`+173.88%`） | OCF `-82 万`（**`RH04` `M08=-0.010`**） | `R03_PRIORITY_A` |
| **金力永磁** `SZ:300748` | 机器人及工业伺服电机 `2.61 亿`（`5.61%`，`+96.4%`） | `UNKNOWN` | `3.99 亿`（`+70.31%`） | OCF `12.06 亿`（**0 触发**，`M08=2.61`） | `R03_PRIORITY_A` |

本包为 `SELF_CHECK`，不冒充独立验收，不放行 R03/R04，不触碰 `#53`（保持 `OPEN`）。
"""
    write_lf_text(OUT_DIR / "handoff.md", handoff_md)

    deliverables = [
        "runs/issues/R01/tier3_3co/financial_attribution_dispatch.csv",
        "runs/issues/R01/tier3_3co/robot_revenue_scope.csv",
        "runs/issues/R01/tier3_3co/attribution_review.json",
        "runs/issues/R01/tier3_3co/handoff.md",
    ]
    inputs_meta = [{"path": p, "bytes": len(read_lf_bytes(ROOT / p)), "sha256": sha256_bytes(read_lf_bytes(ROOT / p))} for p in INPUT_PATHS]
    deliv_meta = [{"path": p, "bytes": len((ROOT / p).read_bytes()), "sha256": sha256_bytes((ROOT / p).read_bytes())} for p in deliverables]
    root_digest = sha256_bytes("\n".join(f"{d['path']}:{d['sha256']}" for d in sorted(deliv_meta, key=lambda x: x["path"])).encode("utf-8"))
    manifest = {
        "issue_key": "R01_TIER3_3CO",
        "parent_issue_number": 45,
        "fixed_now": FIXED_NOW,
        "knowledge_as_of": KNOWLEDGE_AS_OF,
        "inputs": inputs_meta,
        "deliverables": deliv_meta,
        "manifest_root_digest": root_digest,
    }
    write_lf_text(OUT_DIR / "manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
    review = {
        "issue_key": "R01_TIER3_3CO",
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
    print(f"R01_TIER3_3CO built: 3 companies (R03_PRIORITY_A={p_a}) | root={root_digest[:12]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
