#!/usr/bin/env python3
"""Deterministic builder for R01 TIER_3 Lansi Technology (SZ:300433) financial attribution."""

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
FIXED_NOW = os.environ.get("R01_LANSI_FIXED_NOW", "2026-12-02T19:05:00+08:00")
KNOWLEDGE_AS_OF = "2026-10-25"

INPUT_PATHS = [
    "runs/issues/R01/tier3_lansi/release_r01_tier3_lansi.json",
    "runs/issues/R00/tier3_t2a_rem19/acceptance_r00_t3_t2a_rem19_20261202.json",
    "runs/issues/S05/quality_decision_log.csv",
    "runs/issues/S05/quality_flags.csv",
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
    with (ROOT / "runs/issues/S05/quality_decision_log.csv").open("r", encoding="utf-8-sig") as f:
        s05_dec = next(r for r in csv.DictReader(f) if r["security_id"] == "SZ:300433")
    with (ROOT / "runs/issues/S05/quality_flags.csv").open("r", encoding="utf-8-sig") as f:
        s05_flags = {r["metric_id"]: r for r in csv.DictReader(f) if r["security_id"] == "SZ:300433"}

    disp_rows = [{
        "batch_id": "R01_T3_LANSI_01",
        "parent_issue": "45",
        "security_id": "SZ:300433",
        "stock_name": "蓝思科技",
        "market": "SZ",
        "anchor_period": "20260630",
        "r00_source": "R00_TIER3_T2A_REM19",
        "rh_triggered": s05_dec["rh_triggered"],
        "rh_pending": s05_dec["rh_pending"],
        "attribution_verdict": "NON_ROBOT_MAIN_DRAG_AND_TINY_OEM_SHARE",
        "r03_priority_bucket": "R03_OBSERVE_OR_DEFER",
        "knowledge_as_of": KNOWLEDGE_AS_OF,
    }]

    scope_rows = [{
        "security_id": "SZ:300433",
        "stock_name": "蓝思科技",
        "anchor_period": "20260630",
        "knowledge_as_of": KNOWLEDGE_AS_OF,
        "revenue_scope_tier": "SUBSIDIARY_MIXED_DISCLOSED_PURE_UNKNOWN",
        "fy2025_group_rev_cny": "74409731699.21",
        "fy2025_robot_line_desc": "蓝思智能机器人（长沙）有限公司（2025年报p14披露营收超10亿元，人形+四足出货过万台，未进分产品表；10亿元门槛/集团744.10亿=1.3439%仅作门槛测算，不作实际占比断言）",
        "fy2025_robot_rev_cny": "UNKNOWN_GT_1000000000",
        "fy2025_robot_rev_pct": "THRESHOLD_FLOOR_1.3439_PCT",
        "fy2025_pure_robot_rev_cny": "UNKNOWN",
        "h1_2026_group_rev_cny": "28866385614.87",
        "h1_2026_robot_line_desc": "2026半年报p25主要控股参股公司表披露蓝思智能机器人（长沙）有限公司（智能设备与机器人研发、生产与销售）H1营收761,747,665.42元、营业利润73,657,086.86元、净利润69,810,137.13元（子公司混合口径，含智能设备及可能内部交易）；集团合并口径纯机器人收入及毛利率仍UNKNOWN",
        "h1_2026_robot_rev_cny": "761747665.42_SUBSIDIARY_MIXED",
        "h1_2026_robot_rev_pct": "UNKNOWN_CONSOLIDATED_PURE",
        "h1_2026_pure_robot_rev_cny": "UNKNOWN",
        "consolidated_subsidiaries": "蓝思智能机器人（长沙）有限公司(H1营收7.62亿/净利0.70亿，p25)、湖南智启未来科技有限公司(70%)、湖南省智启未来人工智能与机器人研究院有限公司(75%)均并表",
        "non_consolidated_entities": "与智元等合作共建的泰国合资公司尚处备忘录/筹建阶段，不计入2026H1合并收入",
        "scope_boundary_note": "FY25机器人子公司营收超10亿元（以10亿元门槛除以集团744.10亿元得1.3439%，仅作门槛测算）；2026H1该子公司披露营收7.62亿元/净利0.70亿元但涵盖智能设备与机器人混合口径且未扣除内部交易，集团合并纯机器人收入与毛利率仍UNKNOWN，严禁以智能手机/电脑(223.82亿)、汽车(33.72亿)或混合其他智能终端(5.34亿)替代纯机器人收入",
    }]

    attr = {
        "issue_key": "R01_TIER3_LANSI",
        "parent_issue_number": 45,
        "generated_at": FIXED_NOW,
        "knowledge_as_of": KNOWLEDGE_AS_OF,
        "company_count": 1,
        "anchor_split": {"H1_20260630": 1, "9M_20260930": 0},
        "routing_summary": {"R03_PRIORITY_A": 0, "R03_OBSERVE_OR_DEFER": 1},
        "companies": [{
            "security_id": "SZ:300433",
            "stock_name": "蓝思科技",
            "anchor_period": "20260630",
            "r00_source": "R00_TIER3_T2A_REM19",
            "revenue_scope_tier": "SUBSIDIARY_MIXED_DISCLOSED_PURE_UNKNOWN",
            "financial_metrics_from_s02_s05": {
                "surviving_dimensions": s05_dec["surviving_dimensions"],
                "rh_triggered": s05_dec["rh_triggered"],
                "rh_pending": s05_dec["rh_pending"],
                "s05_quality_flags": {
                    mid: {
                        "rh": r["rh"],
                        "metric_status": r["metric_status"],
                        "metric_value": r["metric_value"],
                        "metric_unit": r["metric_unit"],
                        "rh_status": r["rh_status"],
                        "reason": r["reason"],
                    } for mid, r in s05_flags.items()
                },
            },
            "attribution": {
                "revenue_attribution": "2026H1集团营收288.66亿(-12.42%)下滑，主因占比77.54%的智能手机与电脑类营收同比下降17.67%；蓝思智能机器人（长沙）子公司FY25营收超10亿元（以10亿元门槛测算占集团744.10亿元1.3439%，不作实际占比断言），2026H1该子公司披露营收7.62亿元（p25，含智能设备与机器人混合口径），集团合并纯机器人收入仍UNKNOWN，无法对冲消费电子主业下行",
                "margin_attribution": "2026H1合并毛利率16.43%(S05 M04=+2.21pp，RH05未触发)，但含机器人等新兴终端的“其他智能终端”分部毛利率仅7.51%(-0.64pp，不能替代纯机器人毛利率)，且存在大额存货资产减值-4.37亿元",
                "recurring_profit_attribution": "RH06显著触发：2026H1归母净利5.77亿(-49.52%)，扣非净利仅2.78亿(-70.45%)，非经常性损益2.99亿占归母51.84%（其中计入非经常性损益的政府补助为2.026亿元，半年报p7-8；另含衍生品投资收益等），核心盈利大幅承压",
                "cash_flow_attribution": "2026H1经营现金流20.11亿(-53.50%)，因归母基数骤降使M08=3.487(RH04未触发)，但现金流绝对额同比腰斩；保留上游RH02待判状态",
            },
            "leading_indicators_check": {
                "contract_liabilities": "2026H1期末合并合同负债36,149,718.85元（较期初29,505,771.39元+22.52%，半年报p66），未拆分机器人占比",
                "backlog_orders": "UNKNOWN（2025年报与2026半年报未披露机器人量化在手订单金额，不填0）",
                "cip_robot_capacity": "2026H1期末合并在建工程2,730,901,089.71元（较期初897.61M +204.24%，半年报p66），未单列长沙永安/泰国机器人园区金额",
            },
            "attribution_verdict": "NON_ROBOT_MAIN_DRAG_AND_TINY_OEM_SHARE",
            "r03_priority_bucket": "R03_OBSERVE_OR_DEFER",
            "r03_watch_points": "暂不推进R03/R04（归入R03_OBSERVE_OR_DEFER）：集团H1营收-12.42%、扣非-70.45%、OCF-53.50%、触发RH06(非经常性占51.84%)；虽蓝思智能机器人子公司H1披露营收7.62亿/净利0.70亿(p25)，但属智能设备与机器人混合口径且集团合并纯机器人收入与毛利率仍UNKNOWN；待后续财报单列集团合并纯机器人收入/毛利率且集团扣非企稳后复审。",
        }],
    }

    write_lf_csv(OUT_DIR / "financial_attribution_dispatch.csv", list(disp_rows[0].keys()), disp_rows)
    write_lf_csv(OUT_DIR / "robot_revenue_scope.csv", list(scope_rows[0].keys()), scope_rows)
    write_lf_text(OUT_DIR / "attribution_review.json", json.dumps(attr, ensure_ascii=False, indent=2) + "\n")

    ho_md = f"""# R01 财务归因交接摘要（TIER_3 蓝思科技 `SZ:300433`）

- **生成时间**：`{FIXED_NOW}` ｜ **知识截止日**：`{KNOWLEDGE_AS_OF}` ｜ **锚定期**：`20260630`（H1）
- **归因分流结论**：**`R03_OBSERVE_OR_DEFER`**（暂不推进 R03/R04）。
  1. **主业显著下行 + `RH06` 触发**：2026H1 集团营收 `288.66 亿`（`-12.42%`）、归母 `5.77 亿`（`-49.52%`）、**扣非仅 `2.78 亿`（`-70.45%`）**，非经常性损益 `2.99 亿` 占归母 `51.84%`（其中计入非经常性损益的政府补助 `2.026 亿`，半年报 p7-8；叠加存货减值 `-4.37 亿`），OCF 同比 `-53.50%`，同时保留上游 `RH02` 待判。
  2. **子公司披露 vs 集团合并纯机器人 `UNKNOWN`**：FY25 蓝思智能机器人（长沙）子公司营收超 `10 亿元`（按 `10 亿元` 门槛除以集团 `744.10 亿` 得 `1.3439%`，仅作门槛测算）；2026H1 半年报 p25 披露该子公司营收 `761,747,665.42` 元（`7.62 亿`）、营业利润 `0.737 亿`、净利润 `0.698 亿`，但业务范围涵盖智能设备与机器人混合口径，集团合并口径纯机器人收入与毛利率仍为 `UNKNOWN`（混合“其他智能终端”分部毛利率 `7.51%` 不可代用）。
  3. **重启跟踪条件**：待后续定期报告单列机器人分部收入与毛利率、且集团扣非盈利企稳并解除 `RH06` 后重新评估是否升格 R03。
- **放行边界**：本包为 `SELF_CHECK`，不放行 R03，不触碰 `#53`（保持 `OPEN`）。
"""
    write_lf_text(OUT_DIR / "handoff.md", ho_md)

    deliv_paths = [
        "runs/issues/R01/tier3_lansi/financial_attribution_dispatch.csv",
        "runs/issues/R01/tier3_lansi/robot_revenue_scope.csv",
        "runs/issues/R01/tier3_lansi/attribution_review.json",
        "runs/issues/R01/tier3_lansi/handoff.md",
        "runs/issues/R01/tier3_lansi/step_r01_lansi_build.py",
        "runs/issues/R01/tier3_lansi/step_r01_lansi_verify.py",
    ]
    in_meta = [{"path": p, "bytes": len(read_lf_bytes(ROOT / p)), "sha256": sha256_bytes(read_lf_bytes(ROOT / p))} for p in INPUT_PATHS]
    deliv_meta = [{"path": p, "bytes": len((ROOT / p).read_bytes()), "sha256": sha256_bytes((ROOT / p).read_bytes())} for p in sorted(deliv_paths)]
    root_digest = sha256_bytes("\n".join(f"{d['path']}:{d['sha256']}" for d in deliv_meta).encode("utf-8"))

    manifest = {
        "artifact": "R01_TIER3_LANSI_MANIFEST",
        "issue_key": "R01_TIER3_LANSI",
        "parent_issue_number": 45,
        "fixed_now": FIXED_NOW,
        "knowledge_as_of": KNOWLEDGE_AS_OF,
        "inputs": in_meta,
        "deliverables": deliv_meta,
        "manifest_root_digest": root_digest,
    }
    write_lf_text(OUT_DIR / "manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")

    review = {
        "artifact": "R01_TIER3_LANSI_SELF_CHECK",
        "issue_key": "R01_TIER3_LANSI",
        "parent_issue_number": 45,
        "generated_at": FIXED_NOW,
        "knowledge_as_of": KNOWLEDGE_AS_OF,
        "review_nature": "SELF_CHECK",
        "decision": "SELF_CHECK_PASS_WITH_LIMITS",
        "companies_count": 1,
        "r03_priority_a": 0,
        "r03_observe_or_defer": 1,
        "R03_released": False,
        "issue_53_touched": False,
        "issue_53_status": "OPEN",
        "manifest_root_digest": root_digest,
    }
    write_lf_text(OUT_DIR / "review.json", json.dumps(review, ensure_ascii=False, indent=2) + "\n")
    print(f"R01_TIER3_LANSI built: 1 company (R03_PRIORITY_A=0, R03_OBSERVE_OR_DEFER=1) | root={root_digest[:12]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
