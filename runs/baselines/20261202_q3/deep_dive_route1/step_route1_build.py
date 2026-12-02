#!/usr/bin/env python3
"""Deterministic Route-1 deep-dive builder for 4 focus companies under 20261202_q3."""

from __future__ import annotations

import csv
import datetime as dt
import hashlib
import json
import os
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[4]
BASE_DIR = pathlib.Path(__file__).resolve().parents[1]
OUT_DIR = pathlib.Path(__file__).resolve().parent

DEFAULT_FIXED_NOW = "2026-12-02T20:45:00+08:00"
ROUTE1_TARGETS = {"BJ:920593", "SZ:300503", "SZ:301510", "SZ:002472"}


def write_lf_bytes(path: pathlib.Path, data: bytes) -> None:
    clean = data.replace(b"\r\n", b"\n")
    path.write_bytes(clean)


def write_lf_text(path: pathlib.Path, text: str) -> None:
    write_lf_bytes(path, text.encode("utf-8"))


def write_lf_csv(path: pathlib.Path, fieldnames: list[str], rows: list[dict]) -> None:
    import io

    buf = io.StringIO(newline="")
    writer = csv.DictWriter(buf, fieldnames=fieldnames, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    write_lf_bytes(path, buf.getvalue().encode("utf-8"))


def read_lf_bytes(path: pathlib.Path) -> bytes:
    return path.read_bytes().replace(b"\r\n", b"\n")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def load_csv_map(path: pathlib.Path, key: str) -> dict[str, dict]:
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return {row[key]: row for row in csv.DictReader(f)}


def r2(val: float) -> float:
    return round(val, 2)


def r4(val: float) -> float:
    return round(val, 4)


def main() -> int:
    fixed_now = os.environ.get("ROUTE1_FIXED_NOW", DEFAULT_FIXED_NOW)
    fin_map = load_csv_map(BASE_DIR / "q3_financials_14co.csv", "security_id")
    hc_map = load_csv_map(BASE_DIR / "q3_health_check_14co.csv", "security_id")
    scen_rows = list(csv.DictReader((BASE_DIR / "valuation_scenarios_20261202.csv").open("r", encoding="utf-8-sig", newline="")))
    base_scen = {r["security_id"]: r for r in scen_rows if r["scenario"] == "BASE"}

    # Normalize notice_inventory.csv and fetch_route1_notices.py to LF just in case
    for helper in [OUT_DIR / "notice_inventory.csv", OUT_DIR / "fetch_route1_notices.py"]:
        if helper.exists():
            raw = helper.read_bytes()
            if b"\r\n" in raw or raw.startswith(b"\xef\xbb\xbf"):
                if raw.startswith(b"\xef\xbb\xbf"):
                    raw = raw[3:]
                write_lf_bytes(helper, raw)

    # ------------------------------------------------------------------
    # 1. BJ:920593 鼎智科技 Governance & M&A Timeline
    # ------------------------------------------------------------------
    dz_timeline = [
        {
            "event_date": "2025-04-29",
            "announcement_no": "2025-052",
            "event_type": "SHARE_REDUCTION_PLATFORM",
            "subject_or_counterparty": "常州鼎惠实业投资合伙企业（有限合伙）",
            "key_facts_numeric_or_verbatim": "2025-04-28至2025-04-29集中竞价减持864,660股（0.6431%），价格45.00-48.57元/股，总金额39,928,343.05元；减持后持股0股。",
            "source_pdf": "runs/baselines/20261202_q3/deep_dive_route1/originals/BJ_920593_20250429_1223420288.pdf (P1-P2)",
            "governance_or_fundamental_signal": "NEUTRAL_DISCLOSED_PLAN",
        },
        {
            "event_date": "2025-09-12",
            "announcement_no": "2025-146",
            "event_type": "EXOGENOUS_MA_ACQUISITION",
            "subject_or_counterparty": "东莞市赛仑特实业有限公司（51%股权）",
            "key_facts_numeric_or_verbatim": "现金10,082.19万元收购51%股权（100%整体估值19,769.00万元）；赛仑特2024年审计营收6,775.39万元、净利1,332.96万元；2025/2026/2027/2028年业绩承诺扣非前后孰低分别不低于1,350/1,500/2,000/2,450万元（2026-2028累计5,950万元）。",
            "source_pdf": "runs/baselines/20261202_q3/deep_dive_route1/originals/BJ_920593_20250912_1224657784.pdf (P1,P4-P9)",
            "governance_or_fundamental_signal": "M&A_DILUTION_OF_ORGANIC_READOUT",
        },
        {
            "event_date": "2026-01-09",
            "announcement_no": "2026-002",
            "event_type": "SHARE_REDUCTION_PLATFORM",
            "subject_or_counterparty": "常州鼎利实业投资合伙企业（有限合伙，GP为总经理丁泉军）",
            "key_facts_numeric_or_verbatim": "2026-01-05至2026-01-09集中竞价减持2,235,808股（占总股本190,304,392股的1.1749%），价格36-37.53元/股，总金额81,435,365.98元；减持后剩余1,034,095股（0.5434%）。",
            "source_pdf": "runs/baselines/20261202_q3/deep_dive_route1/originals/BJ_920593_20260109_1224927816.pdf (P1-P2)",
            "governance_or_fundamental_signal": "INSIDER_PLATFORM_LIQUIDATION",
        },
        {
            "event_date": "2026-08-26",
            "announcement_no": "2026H1_REPORT",
            "event_type": "CONSOLIDATION_AND_ORGANIC_CHECK",
            "subject_or_counterparty": "江苏鼎智智能控制科技股份有限公司（2026H1）",
            "key_facts_numeric_or_verbatim": "H1营收19,631.15万元（+58.92%/同比+7,278.01万元），其中2025年12月起并表的东莞赛仑特本期新增合并营收4,720.66万元（占同比增量的64.86%）；综合毛利率45.91%，归母净利1,773.84万元（-11.61%，剔除股份支付2,751.15万元/+27.69%）。",
            "source_pdf": "sources/collection/originals/920593/h1_2026/DOC-AD06545817CDD238.pdf (P11,P14)",
            "governance_or_fundamental_signal": "CONSOLIDATION_DRIVEN_GROWTH",
        },
        {
            "event_date": "2026-08-28",
            "announcement_no": "2026-087",
            "event_type": "BOARD_TRANSITION",
            "subject_or_counterparty": "华盛（新任董事长）/ 华荣伟（前任董事长） / 苏达 / 丁泉军",
            "key_facts_numeric_or_verbatim": "2026-08-27第三届董事会选举华盛（1990年11月生，控股股东江苏雷利董事，系第二届董事长华荣伟之子，直接持股0股）为董事长；华荣伟系实控人、董事苏达母亲的兄弟；丁泉军连任总经理（持股33,730,607股，17.7300%）。",
            "source_pdf": "runs/baselines/20261202_q3/deep_dive_route1/originals/BJ_920593_20260828_1225532638.pdf (P1-P2,P6)",
            "governance_or_fundamental_signal": "CONTROL_FAMILY_SUCCESSION",
        },
        {
            "event_date": "2026-09-01",
            "announcement_no": "CSC_2026H1_SUPERVISION",
            "event_type": "SPONSOR_SUPERVISION_CHECK",
            "subject_or_counterparty": "中信建投证券（2026H1持续督导跟踪报告）",
            "key_facts_numeric_or_verbatim": "保荐机构称2026H1信息披露、三会运作、关联交易等10项均“无”发现问题，截至2026-06-30控股股东、实控人、董监高持股无质押或冻结。",
            "source_pdf": "runs/baselines/20261202_q3/deep_dive_route1/originals/BJ_920593_20260901_1225542743.pdf (P1-P4)",
            "governance_or_fundamental_signal": "PRE_INVESTIGATION_CLEAN_SUPERVISION",
        },
        {
            "event_date": "2026-10-28",
            "announcement_no": "2026Q3_REPORT",
            "event_type": "Q3_FINANCIALS_WITH_CONSOLIDATION",
            "subject_or_counterparty": "江苏鼎智智能控制科技股份有限公司（9M 2026）",
            "key_facts_numeric_or_verbatim": "9M营收335,285,525.82元（+74.67%），毛利率43.49%（-7.09pp），归母净利33,183,509.44元（+26.23%），OCF 50,397,893.71元（M08=1.5188），但Q3单季OCF -589,832.15元；赛仑特9M独立净利润未披露（UNKNOWN）。",
            "source_pdf": "runs/baselines/20261202_q3/originals/BJ_920593_2026Q3.pdf (P3-P5,P12,P19)",
            "governance_or_fundamental_signal": "GM_COMPRESSION_AND_NON_ORGANIC",
        },
        {
            "event_date": "2026-11-04",
            "announcement_no": "2026-100",
            "event_type": "CSRC_INVESTIGATION_CONTROLLER",
            "subject_or_counterparty": "实际控制人、董事苏达",
            "key_facts_numeric_or_verbatim": "实际控制人、董事苏达于2026-11-04收到中国证监会《立案告知书》，因涉嫌信息披露、减持违法违规被决定立案；截至2026-12-02调查结论及处罚结果UNKNOWN。",
            "source_pdf": "runs/baselines/20261202_q3/deep_dive_route1/originals/BJ_920593_20261104_1225658351.pdf (P1-P2)",
            "governance_or_fundamental_signal": "GOVERNANCE_RED_FLAG",
        },
        {
            "event_date": "2026-11-25",
            "announcement_no": "2026-104",
            "event_type": "CSRC_INVESTIGATION_COMPANY_AND_FORMER_CHAIR",
            "subject_or_counterparty": "鼎智科技（公司）及前任董事长华荣伟",
            "key_facts_numeric_or_verbatim": "公司于2026-11-25收到《立案告知书》（证监立案字0102026045号，涉嫌信息披露违法违规）；前任董事长华荣伟同日收到《立案告知书》（证监立案字0102026044号，涉嫌信息披露、减持违法违规）；截至2026-12-02结论UNKNOWN。",
            "source_pdf": "runs/baselines/20261202_q3/deep_dive_route1/originals/BJ_920593_20261125_1225689210.pdf (P1-P2)",
            "governance_or_fundamental_signal": "DOWNGRADE_TO_GOVERNANCE_WATCH_HOLD",
        },
    ]

    # ------------------------------------------------------------------
    # 2. SZ:300503 昊志机电 & SZ:301510 固高科技 AR & Cash Collection
    # ------------------------------------------------------------------
    ar_rows = [
        {
            "security_id": "SZ:300503",
            "stock_name": "昊志机电",
            "period": "FY2024",
            "period_end": "2024-12-31",
            "revenue_cny": 1306691990.42,
            "cash_received_sales_cny": 911229005.13,
            "cash_to_rev_pct": r2(911229005.13 / 1306691990.42 * 100.0),
            "net_profit_attr_cny": "NOT_EXTRACTED_IN_R1",
            "ocf_cny": 134964770.38,
            "m08_ocf_to_np": "NOT_APPLICABLE",
            "ar_gross_cny": 740284027.68,
            "ar_bad_debt_cny": 131782414.30,
            "ar_net_cny": r2(740284027.68 - 131782414.30),
            "ar_aging_le1y_cny": 600065987.63,
            "ar_aging_1_2y_cny": 24185733.85,
            "ar_aging_2_3y_cny": 13768725.52,
            "ar_aging_gt3y_cny": 102263580.68,
            "single_item_gross_cny": "NOT_EXTRACTED_IN_R1",
            "single_item_reserve_cny": 108173790.88,
            "combo_le1y_reserve_rate_pct": 3.00,
            "top5_ar_gross_cny": "NOT_EXTRACTED_IN_R1",
            "top5_ar_pct": "NOT_EXTRACTED_IN_R1",
            "notes_receivable_net_cny": "NOT_EXTRACTED_IN_R1",
            "ar_financing_net_cny": "NOT_EXTRACTED_IN_R1",
            "ar_financing_derecognized_cny": "NOT_EXTRACTED_IN_R1",
            "credit_impairment_loss_cny": -565220.96,
            "inventory_net_cny": "NOT_EXTRACTED_IN_R1",
            "source_ref": "sources/collection/originals/300503/annual_2025/DOC-6D90B7996578185B.pdf (P122,P125,P177,P180,2024comparative)",
        },
        {
            "security_id": "SZ:300503",
            "stock_name": "昊志机电",
            "period": "FY2025",
            "period_end": "2025-12-31",
            "revenue_cny": 1594735228.37,
            "cash_received_sales_cny": 977917425.06,
            "cash_to_rev_pct": r2(977917425.06 / 1594735228.37 * 100.0),
            "net_profit_attr_cny": "NOT_EXTRACTED_IN_R1",
            "ocf_cny": 125928612.50,
            "m08_ocf_to_np": "NOT_APPLICABLE",
            "ar_gross_cny": 913906918.57,
            "ar_bad_debt_cny": 138358090.80,
            "ar_net_cny": 775548827.77,
            "ar_aging_le1y_cny": 764598501.45,
            "ar_aging_1_2y_cny": 40751836.73,
            "ar_aging_2_3y_cny": 5676772.00,
            "ar_aging_gt3y_cny": 102879808.39,
            "single_item_gross_cny": 111727749.89,
            "single_item_reserve_cny": 108158359.29,
            "combo_le1y_reserve_rate_pct": 3.00,
            "top5_ar_gross_cny": 238646044.87,
            "top5_ar_pct": 26.12,
            "notes_receivable_net_cny": 188354439.13,
            "ar_financing_net_cny": 93388724.37,
            "ar_financing_derecognized_cny": "NOT_EXTRACTED_IN_R1",
            "credit_impairment_loss_cny": -11012810.56,
            "inventory_net_cny": 559023400.16,
            "source_ref": "sources/collection/originals/300503/annual_2025/DOC-6D90B7996578185B.pdf (P117,P122,P125,P177-P180); Q3 PDF p.3,p.10 beg",
        },
        {
            "security_id": "SZ:300503",
            "stock_name": "昊志机电",
            "period": "H1_2026",
            "period_end": "2026-06-30",
            "revenue_cny": 1166348469.27,
            "cash_received_sales_cny": 695668085.11,
            "cash_to_rev_pct": r2(695668085.11 / 1166348469.27 * 100.0),
            "net_profit_attr_cny": 232342843.01,
            "ocf_cny": 51623946.38,
            "m08_ocf_to_np": r4(51623946.38 / 232342843.01),
            "ar_gross_cny": 1183347922.25,
            "ar_bad_debt_cny": 143860945.09,
            "ar_net_cny": 1039486977.16,
            "ar_aging_le1y_cny": 1056410524.63,
            "ar_aging_1_2y_cny": 16412752.40,
            "ar_aging_2_3y_cny": 9966172.55,
            "ar_aging_gt3y_cny": 100558472.67,
            "single_item_gross_cny": 107379573.77,
            "single_item_reserve_cny": 104126351.36,
            "combo_le1y_reserve_rate_pct": 3.00,
            "top5_ar_gross_cny": 330465919.29,
            "top5_ar_pct": 27.93,
            "notes_receivable_net_cny": "UNKNOWN",
            "ar_financing_net_cny": "UNKNOWN",
            "ar_financing_derecognized_cny": 321302734.07,
            "credit_impairment_loss_cny": "UNKNOWN",
            "inventory_net_cny": "UNKNOWN",
            "source_ref": "sources/collection/originals/300503/h1_2026/DOC-526AAF546AFEBA1A.pdf (P8,P66,P104-P109)",
        },
        {
            "security_id": "SZ:300503",
            "stock_name": "昊志机电",
            "period": "9M_2026",
            "period_end": "2026-09-30",
            "revenue_cny": 1839393027.90,
            "cash_received_sales_cny": 1087119610.62,
            "cash_to_rev_pct": r2(1087119610.62 / 1839393027.90 * 100.0),
            "net_profit_attr_cny": 373990568.39,
            "ocf_cny": 72026330.41,
            "m08_ocf_to_np": r4(72026330.41 / 373990568.39),
            "ar_gross_cny": "UNKNOWN",
            "ar_bad_debt_cny": "UNKNOWN",
            "ar_net_cny": 1161291101.32,
            "ar_aging_le1y_cny": "UNKNOWN",
            "ar_aging_1_2y_cny": "UNKNOWN",
            "ar_aging_2_3y_cny": "UNKNOWN",
            "ar_aging_gt3y_cny": "UNKNOWN",
            "single_item_gross_cny": "UNKNOWN",
            "single_item_reserve_cny": "UNKNOWN",
            "combo_le1y_reserve_rate_pct": "UNKNOWN",
            "top5_ar_gross_cny": "UNKNOWN",
            "top5_ar_pct": "UNKNOWN",
            "notes_receivable_net_cny": 155303648.06,
            "ar_financing_net_cny": 91217099.98,
            "ar_financing_derecognized_cny": "UNKNOWN",
            "credit_impairment_loss_cny": -11104044.17,
            "inventory_net_cny": 783613578.30,
            "source_ref": "runs/baselines/20261202_q3/originals/SZ_300503_2026Q3.pdf (P4,P11-P14)",
        },
        {
            "security_id": "SZ:300503",
            "stock_name": "昊志机电",
            "period": "Q3_2026_STANDALONE",
            "period_end": "2026-09-30",
            "revenue_cny": r2(1839393027.90 - 1166348469.27),
            "cash_received_sales_cny": r2(1087119610.62 - 695668085.11),
            "cash_to_rev_pct": r2((1087119610.62 - 695668085.11) / (1839393027.90 - 1166348469.27) * 100.0),
            "net_profit_attr_cny": r2(373990568.39 - 232342843.01),
            "ocf_cny": r2(72026330.41 - 51623946.38),
            "m08_ocf_to_np": r4((72026330.41 - 51623946.38) / (373990568.39 - 232342843.01)),
            "ar_gross_cny": "UNKNOWN",
            "ar_bad_debt_cny": "UNKNOWN",
            "ar_net_cny": 1161291101.32,
            "ar_aging_le1y_cny": "UNKNOWN",
            "ar_aging_1_2y_cny": "UNKNOWN",
            "ar_aging_2_3y_cny": "UNKNOWN",
            "ar_aging_gt3y_cny": "UNKNOWN",
            "single_item_gross_cny": "UNKNOWN",
            "single_item_reserve_cny": "UNKNOWN",
            "combo_le1y_reserve_rate_pct": "UNKNOWN",
            "top5_ar_gross_cny": "UNKNOWN",
            "top5_ar_pct": "UNKNOWN",
            "notes_receivable_net_cny": 155303648.06,
            "ar_financing_net_cny": 91217099.98,
            "ar_financing_derecognized_cny": "UNKNOWN",
            "credit_impairment_loss_cny": "UNKNOWN",
            "inventory_net_cny": 783613578.30,
            "source_ref": "DERIVED_9M_MINUS_H1 (9M SZ_300503_2026Q3.pdf minus H1 DOC-526AAF546AFEBA1A.pdf)",
        },
        # 301510 固高科技
        {
            "security_id": "SZ:301510",
            "stock_name": "固高科技",
            "period": "FY2024",
            "period_end": "2024-12-31",
            "revenue_cny": 417763214.55,
            "cash_received_sales_cny": 318694477.28,
            "cash_to_rev_pct": r2(318694477.28 / 417763214.55 * 100.0),
            "net_profit_attr_cny": "NOT_EXTRACTED_IN_R1",
            "ocf_cny": 22427332.73,
            "m08_ocf_to_np": "NOT_APPLICABLE",
            "ar_gross_cny": 212967631.58,
            "ar_bad_debt_cny": 17894860.96,
            "ar_net_cny": 195072770.62,
            "ar_aging_le1y_cny": 159862937.58,
            "ar_aging_1_2y_cny": 43648612.67,
            "ar_aging_2_3y_cny": 5069515.25,
            "ar_aging_gt3y_cny": 4386566.08,
            "single_item_gross_cny": 1985488.66,
            "single_item_reserve_cny": 1985488.66,
            "combo_le1y_reserve_rate_pct": 5.00,
            "top5_ar_gross_cny": "NOT_EXTRACTED_IN_R1",
            "top5_ar_pct": "NOT_EXTRACTED_IN_R1",
            "notes_receivable_net_cny": "NOT_EXTRACTED_IN_R1",
            "ar_financing_net_cny": 50376243.74,
            "ar_financing_derecognized_cny": "NOT_EXTRACTED_IN_R1",
            "credit_impairment_loss_cny": "NOT_EXTRACTED_IN_R1",
            "inventory_net_cny": "NOT_EXTRACTED_IN_R1",
            "source_ref": "sources/collection/originals/301510/annual_2025/DOC-15E7B10078D8845B.pdf (P74,P77-P78,P132,P136,2024comparative)",
        },
        {
            "security_id": "SZ:301510",
            "stock_name": "固高科技",
            "period": "FY2025",
            "period_end": "2025-12-31",
            "revenue_cny": 549585556.38,
            "cash_received_sales_cny": 347716858.82,
            "cash_to_rev_pct": r2(347716858.82 / 549585556.38 * 100.0),
            "net_profit_attr_cny": "NOT_EXTRACTED_IN_R1",
            "ocf_cny": 33513079.94,
            "m08_ocf_to_np": "NOT_APPLICABLE",
            "ar_gross_cny": 296136794.41,
            "ar_bad_debt_cny": 39798254.77,
            "ar_net_cny": 256338539.64,
            "ar_aging_le1y_cny": 229650963.88,
            "ar_aging_1_2y_cny": 31771594.08,
            "ar_aging_2_3y_cny": 26671588.29,
            "ar_aging_gt3y_cny": 8042648.16,
            "single_item_gross_cny": 20374637.65,
            "single_item_reserve_cny": 12764097.34,
            "combo_le1y_reserve_rate_pct": 5.00,
            "top5_ar_gross_cny": "NOT_EXTRACTED_IN_R1",
            "top5_ar_pct": "NOT_EXTRACTED_IN_R1",
            "notes_receivable_net_cny": 32666612.29,
            "ar_financing_net_cny": 63358097.81,
            "ar_financing_derecognized_cny": "NOT_EXTRACTED_IN_R1",
            "credit_impairment_loss_cny": "NOT_EXTRACTED_IN_R1",
            "inventory_net_cny": 145232142.12,
            "source_ref": "sources/collection/originals/301510/annual_2025/DOC-15E7B10078D8845B.pdf (P74,P77-P78,P132-P136); Q3 P4",
        },
        {
            "security_id": "SZ:301510",
            "stock_name": "固高科技",
            "period": "H1_2026",
            "period_end": "2026-06-30",
            "revenue_cny": 390734619.34,
            "cash_received_sales_cny": 224502927.89,
            "cash_to_rev_pct": r2(224502927.89 / 390734619.34 * 100.0),
            "net_profit_attr_cny": 83737585.69,
            "ocf_cny": -824116.02,
            "m08_ocf_to_np": r4(-824116.02 / 83737585.69),
            "ar_gross_cny": 415569102.46,
            "ar_bad_debt_cny": 47116573.34,
            "ar_net_cny": 368452529.12,
            "ar_aging_le1y_cny": 356590507.85,
            "ar_aging_1_2y_cny": 23726880.81,
            "ar_aging_2_3y_cny": 25059642.47,
            "ar_aging_gt3y_cny": 10192071.33,
            "single_item_gross_cny": 16359374.65,
            "single_item_reserve_cny": 12744097.34,
            "combo_le1y_reserve_rate_pct": 5.00,
            "top5_ar_gross_cny": 102883446.26,
            "top5_ar_pct": 24.58,
            "notes_receivable_net_cny": 39029680.30,
            "ar_financing_net_cny": 40086392.49,
            "ar_financing_derecognized_cny": 50829142.06,
            "credit_impairment_loss_cny": "UNKNOWN",
            "inventory_net_cny": "UNKNOWN",
            "source_ref": "sources/collection/originals/301510/h1_2026/DOC-200BF750C8A6F81C.pdf (P7,P55,P104-P109)",
        },
        {
            "security_id": "SZ:301510",
            "stock_name": "固高科技",
            "period": "9M_2026",
            "period_end": "2026-09-30",
            "revenue_cny": 644811498.17,
            "cash_received_sales_cny": 358694908.63,
            "cash_to_rev_pct": r2(358694908.63 / 644811498.17 * 100.0),
            "net_profit_attr_cny": 150443312.42,
            "ocf_cny": 9052529.35,
            "m08_ocf_to_np": r4(9052529.35 / 150443312.42),
            "ar_gross_cny": "UNKNOWN",
            "ar_bad_debt_cny": "UNKNOWN",
            "ar_net_cny": 375039982.64,
            "ar_aging_le1y_cny": "UNKNOWN",
            "ar_aging_1_2y_cny": "UNKNOWN",
            "ar_aging_2_3y_cny": "UNKNOWN",
            "ar_aging_gt3y_cny": "UNKNOWN",
            "single_item_gross_cny": "UNKNOWN",
            "single_item_reserve_cny": "UNKNOWN",
            "combo_le1y_reserve_rate_pct": "UNKNOWN",
            "top5_ar_gross_cny": "UNKNOWN",
            "top5_ar_pct": "UNKNOWN",
            "notes_receivable_net_cny": 58643785.04,
            "ar_financing_net_cny": 79758545.38,
            "ar_financing_derecognized_cny": "UNKNOWN",
            "credit_impairment_loss_cny": -9246094.98,
            "inventory_net_cny": 264973615.40,
            "source_ref": "runs/baselines/20261202_q3/originals/SZ_301510_2026Q3.pdf (P2-P4,P8-P11)",
        },
        {
            "security_id": "SZ:301510",
            "stock_name": "固高科技",
            "period": "Q3_2026_STANDALONE",
            "period_end": "2026-09-30",
            "revenue_cny": r2(644811498.17 - 390734619.34),
            "cash_received_sales_cny": r2(358694908.63 - 224502927.89),
            "cash_to_rev_pct": r2((358694908.63 - 224502927.89) / (644811498.17 - 390734619.34) * 100.0),
            "net_profit_attr_cny": r2(150443312.42 - 83737585.69),
            "ocf_cny": r2(9052529.35 - (-824116.02)),
            "m08_ocf_to_np": r4((9052529.35 - (-824116.02)) / (150443312.42 - 83737585.69)),
            "ar_gross_cny": "UNKNOWN",
            "ar_bad_debt_cny": "UNKNOWN",
            "ar_net_cny": 375039982.64,
            "ar_aging_le1y_cny": "UNKNOWN",
            "ar_aging_1_2y_cny": "UNKNOWN",
            "ar_aging_2_3y_cny": "UNKNOWN",
            "ar_aging_gt3y_cny": "UNKNOWN",
            "single_item_gross_cny": "UNKNOWN",
            "single_item_reserve_cny": "UNKNOWN",
            "combo_le1y_reserve_rate_pct": "UNKNOWN",
            "top5_ar_gross_cny": "UNKNOWN",
            "top5_ar_pct": "UNKNOWN",
            "notes_receivable_net_cny": 58643785.04,
            "ar_financing_net_cny": 79758545.38,
            "ar_financing_derecognized_cny": "UNKNOWN",
            "credit_impairment_loss_cny": "UNKNOWN",
            "inventory_net_cny": 264973615.40,
            "source_ref": "DERIVED_9M_MINUS_H1 (9M SZ_301510_2026Q3.pdf minus H1 DOC-200BF750C8A6F81C.pdf)",
        },
    ]

    # Note: verify FY25 300503 single_item_gross_cny from H1 2026 comparative beg column!
    # Check arithmetic in 300503 FY25: 913,906,918.57 - 802,179,168.68 = 111,727,749.89!
    # Wait: let's keep 111727749.89 exact (913906918.57 - 802179168.68 = 111727749.89).

    # ------------------------------------------------------------------
    # 3. SZ:002472 双环传动 Huandong Spin-off Termination & Proxy Series
    # ------------------------------------------------------------------
    hd_rows = [
        {
            "record_type": "REDUCER_SEGMENT",
            "period": "FY2024",
            "metric_scope": "合并口径-分产品：减速器及其他（附注分解）",
            "revenue_cny": 654867324.94,
            "cost_cny": 464171259.33,
            "gross_margin_pct": r2((654867324.94 - 464171259.33) / 654867324.94 * 100.0),
            "minority_profit_cny": 32690512.67,
            "parent_np_cny": 1023911091.96,
            "huandong_standalone_np_cny": "UNKNOWN",
            "note": "含环动科技及其他减速器/相关业务；年报P150披露与FY25附注不同口径，FY25 MD&A P18列示减速器及其他营收795,052,336.68（含其他业务）而附注主营分解为792,965,536.56。",
            "source_ref": "sources/collection/originals/002472/annual_2024/DOC-3AF0C35027C0D5AC.pdf (P150); DOC-4C864890A91654C6.pdf (P85)",
        },
        {
            "record_type": "REDUCER_SEGMENT",
            "period": "H1_2025",
            "metric_scope": "合并口径-分产品：减速器及其他（附注39）",
            "revenue_cny": 348990082.38,
            "cost_cny": 190686605.99,
            "gross_margin_pct": r2((348990082.38 - 190686605.99) / 348990082.38 * 100.0),
            "minority_profit_cny": 37756157.90,
            "parent_np_cny": 577148322.58,
            "huandong_standalone_np_cny": "UNKNOWN",
            "note": "环动科技持股61.29%；因双环传动将重要子公司门槛设为资产/收入/利润总额同时超集团15%（H1_2025 P56），年报/半年报均未单列环动科技净利润（未逐项披露未达哪项15%阈值：UNKNOWN）。",
            "source_ref": "sources/collection/originals/002472/h1_2025/DOC-59DC0F5AC7CF3394.pdf (P44,P56,P99)",
        },
        {
            "record_type": "REDUCER_SEGMENT",
            "period": "FY2025",
            "metric_scope": "合并口径-分产品：减速器及其他（附注主营分解；MD&A合计795,052,336.68）",
            "revenue_cny": 792965536.56,
            "cost_cny": 487942309.59,
            "gross_margin_pct": r2((792965536.56 - 487942309.59) / 792965536.56 * 100.0),
            "minority_profit_cny": 63756638.96,
            "parent_np_cny": 1261517918.31,
            "huandong_standalone_np_cny": "UNKNOWN",
            "note": "同受15%重要性门槛约束未单列环动科技单体财报；合并少数股东损益同比+95.03%，含环动科技(61.29%)、环驱科技(55%)、三多乐(55%)等非全资子公司。",
            "source_ref": "sources/collection/originals/002472/annual_2025/DOC-4C864890A91654C6.pdf (P18,P85,P97,P145)",
        },
        {
            "record_type": "REDUCER_SEGMENT",
            "period": "H1_2026",
            "metric_scope": "合并口径-分产品：减速器及其他（附注40；营收同比+26.18%）",
            "revenue_cny": 440341985.30,
            "cost_cny": 231286312.42,
            "gross_margin_pct": r2((440341985.30 - 231286312.42) / 440341985.30 * 100.0),
            "minority_profit_cny": 35223690.23,
            "parent_np_cny": 586654329.98,
            "huandong_standalone_np_cny": "UNKNOWN",
            "note": "减速器及其他毛利率47.48%（同比+2.12pp），居集团各板块首位（对比乘用车齿轮23.48%、集团综合26.77%）；但Q2末仍表述分拆处于反馈问询阶段。",
            "source_ref": "sources/collection/originals/002472/h1_2026/DOC-5CF373BAD33AF333.pdf (P15,P47,P60,P106,P125)",
        },
        {
            "record_type": "CONSOLIDATED_MINORITY_PROXY",
            "period": "9M_2025",
            "metric_scope": "合并利润表：少数股东损益（9M25对比期）",
            "revenue_cny": "UNKNOWN",
            "cost_cny": "UNKNOWN",
            "gross_margin_pct": "UNKNOWN",
            "minority_profit_cny": 54028942.02,
            "parent_np_cny": 898391615.86,
            "huandong_standalone_np_cny": "UNKNOWN",
            "note": "三季报不披露分产品明细，减速器及其他9M25营收成本未披露。",
            "source_ref": "runs/baselines/20261202_q3/originals/SZ_002472_2026Q3.pdf (PDF p.8)",
        },
        {
            "record_type": "CONSOLIDATED_MINORITY_PROXY",
            "period": "9M_2026",
            "metric_scope": "合并利润表：少数股东损益（9M26，同比+5.83%；期末少数股东权益545,853,069.23 vs 期初492,304,098.67）",
            "revenue_cny": "UNKNOWN",
            "cost_cny": "UNKNOWN",
            "gross_margin_pct": "UNKNOWN",
            "minority_profit_cny": 57178102.65,
            "parent_np_cny": 919990398.94,
            "huandong_standalone_np_cny": "UNKNOWN",
            "note": "2026-09-04公告终止环动科技科创板分拆（公告2026-034），2026-09-21第二次临时股东会高票通过（总表决同意99.8308%、中小股东同意99.8303%，实控人回避117,209,672股）。Q3单季衍生少数股东损益21,954,412.42元（vs Q3_2025 16,272,784.12元，+34.91% YoY）。",
            "source_ref": "runs/baselines/20261202_q3/originals/SZ_002472_2026Q3.pdf (PDF p.7-p.8); 20260904_1225547331.pdf; 20260922_1225574870.pdf",
        },
    ]

    # ------------------------------------------------------------------
    # 4. Executive Route-1 Findings Summary CSV (4 Companies / 3 Routes)
    # ------------------------------------------------------------------
    findings_rows = [
        {
            "security_id": "BJ:920593",
            "stock_name": "鼎智科技",
            "route1_topic": "CSRC_INVESTIGATION_AND_MA_QUALITY",
            "prior_pool_stance_1202": "CORE_R04",
            "updated_route1_stance": "GOVERNANCE_WATCH_HOLD",
            "key_fact_summary": "2026-11-04实控人兼董事苏达因涉嫌信息披露、减持违法违规被证监会立案（2026-100）；2026-11-25公司（证监立案字0102026045号）及前任董事长华荣伟（0102026044号）再获立案（2026-104）；8月27日已换届由华荣伟之子华盛（1990年生、直接持股0）接任董事长。另H1营收+58.92%（+7,278万）中64.86%（4,721万）来自2025-12并表的赛仑特（10,082万现金收购51%）。",
            "core_risk_or_divergence": "实控人+前董事长+上市公司三方均处于证监会立案调查期且处罚未落地（UNKNOWN），同时9M毛利率-7.09pp、并表驱动高增速。",
            "required_reentry_or_validation_trigger": "1) 证监会正式结案/行政处罚决定明确无重大违法退市/财务造假风险；2) 2026年报单独拆分赛仑特业绩与内生电机增速，且内生毛利率与净利同步修复。",
            "record_nature": "FACT_PLUS_RESEARCH_JUDGMENT",
        },
        {
            "security_id": "SZ:300503",
            "stock_name": "昊志机电",
            "route1_topic": "AR_QUALITY_AND_M08_DIVERGENCE",
            "prior_pool_stance_1202": "CORE_R04_VERIFY_AR",
            "updated_route1_stance": "CORE_R04_HOLD_WITH_CASH_MONITOR",
            "key_fact_summary": "9M净利3.74亿（+207.62%）但OCF仅7,203万（M08=0.1926，Q3单季M08=0.1440）；9M收现比59.10%（Q3 58.16% vs FY24 69.74%）。H1末应收账款账面余额11.83亿（P104）：其中>3年账龄余额1.01亿（10,055.85万，含>5年8,698.92万），按单项计提余额1.07亿（10,737.96万，占9.07%，主要为远洋翔瑞6,961万、嘉泰数控1,409万等历史遗留坏账）已计提坏账96.97%（10,412.64万）；账龄组合10.76亿中97.62%在1年内（仅按3.00%计提）。另H1 P109披露资产负债表日尚未到期的已背书/贴现终止确认应收款项融资期末余额3.21亿（实际当期直接支付供应商的累计数UNKNOWN）。",
            "core_risk_or_divergence": "主要可验证压制项为营收+60.90%高增带来的营运资金占用（应收净额年初至今+49.74%至11.61亿）；票据背书替代现金回流的具体抵消幅度UNKNOWN（研究假设）；次要黄灯为Q3信用减值损失-1,110万（+30.33%，“部分客户未按期付款”）及实控人汤秀清H1末质押率36.02%。",
            "required_reentry_or_validation_trigger": "2026年报/2027Q1核验：1) 1年以内应收占比维持>=95%、1-2年无大幅迁徙；2) 收现比回升且OCF/净利（M08）向>=0.50修复；3) 实控人质押率不继续上行。",
            "record_nature": "FACT_PLUS_RESEARCH_JUDGMENT",
        },
        {
            "security_id": "SZ:301510",
            "stock_name": "固高科技",
            "route1_topic": "AR_QUALITY_AND_CREDIT_POLICY_CHANGE",
            "prior_pool_stance_1202": "CORE_R04_VERIFY_AR",
            "updated_route1_stance": "CORE_R04_CAUTION_DOWNGRADE_WATCH",
            "key_fact_summary": "9M净利1.50亿（+237.19%）而OCF仅905万（M08=0.0602；H1 OCF为-82万，Q3单季M08仅0.1481）。收现比由FY24的76.29%连续下滑至FY25 63.27%、H1 57.46%、9M 55.63%、Q3单季52.82%；H1末资产负债表日尚未到期终止确认应收款项融资仅5,083万。Q3季报PDF第3页明确披露应收账款年初至今+46.31%（至3.75亿）系“营收增长及信用政策变化”所致（公告未指明政策调整方向，方向记UNKNOWN），叠加存货+82.45%至2.65亿、应收票据+79.52%至5,864万、信用减值+126.03%至-925万；单项计提金石机器人常州1,357万已提73.35%。",
            "core_risk_or_divergence": "相比昊志机电，固高科技的低收现比叠加了明确公告的“信用政策变化”（研究假设可能存在部分客户账期放宽，待年报验证）与+82.45%存货备货占用，回款质量实质转弱风险高于昊志。",
            "required_reentry_or_validation_trigger": "若2026年报应收净额/存货周转继续恶化且M08仍低于0.30、未出现集中现金回笼，则触发核心池降级至观察。",
            "record_nature": "FACT_PLUS_RESEARCH_JUDGMENT",
        },
        {
            "security_id": "SZ:002472",
            "stock_name": "双环传动",
            "route1_topic": "HUANDONG_SPINOFF_TERM_AND_VALUATION",
            "prior_pool_stance_1202": "CORE_R04_ANCHOR",
            "updated_route1_stance": "CORE_R04_ANCHOR_CONFIRMED",
            "key_fact_summary": "2026-09-04公告（2026-034）终止控股子公司环动科技（持股61.29%）科创板分拆上市并撤回申请文件，09-21临时股东会高票通过（中小股东同意99.8303%，实控人回避1.17亿股）。口径区分：环动科技仍100%纳入公司合并财务报表，且母公司股东保留61.29%归母经济权益不被新发IPO股本稀释（其余38.71%归属少数股东）；集团9M OCF 14.27亿（M08 1.55x），12-02市值350.71亿对应2026E Base情景预测扣非净利假设（12.30亿）隐含PE为28.51x。透明度代价：公司将重要子公司门槛设为资产/收入/利润同时超集团15%（未具体披露环动未达哪几项：UNKNOWN），分拆终止后单体盈利/订单停止公开（UNKNOWN），仅能通过“减速器及其他”分部（H1营收4.40亿/+26.18%，毛利率47.48%/+2.12pp，集团最高）及合并少数股东损益（Q3单季2,195万/+34.91%，含其他非全资子公司）间接跟踪。",
            "core_risk_or_divergence": "非经营性风险可控，核心影响是机器人减速器单体财务透明度下降及短期失去分拆估值催化，但主业现金流扎实且61.29%权益无稀释。",
            "required_reentry_or_validation_trigger": "持续跟踪年报/半年报“减速器及其他”收入与47%级别毛利率的延续性，以及公司后续是否重新启动其他资本运作或自愿披露环动科技经营数据。",
            "record_nature": "FACT_PLUS_RESEARCH_JUDGMENT",
        },
    ]

    write_lf_csv(
        OUT_DIR / "dingzhi_governance_timeline_920593.csv",
        [
            "event_date",
            "announcement_no",
            "event_type",
            "subject_or_counterparty",
            "key_facts_numeric_or_verbatim",
            "source_pdf",
            "governance_or_fundamental_signal",
        ],
        dz_timeline,
    )

    write_lf_csv(
        OUT_DIR / "ar_quality_comparison_300503_301510.csv",
        [
            "security_id",
            "stock_name",
            "period",
            "period_end",
            "revenue_cny",
            "cash_received_sales_cny",
            "cash_to_rev_pct",
            "net_profit_attr_cny",
            "ocf_cny",
            "m08_ocf_to_np",
            "ar_gross_cny",
            "ar_bad_debt_cny",
            "ar_net_cny",
            "ar_aging_le1y_cny",
            "ar_aging_1_2y_cny",
            "ar_aging_2_3y_cny",
            "ar_aging_gt3y_cny",
            "single_item_gross_cny",
            "single_item_reserve_cny",
            "combo_le1y_reserve_rate_pct",
            "top5_ar_gross_cny",
            "top5_ar_pct",
            "notes_receivable_net_cny",
            "ar_financing_net_cny",
            "ar_financing_derecognized_cny",
            "credit_impairment_loss_cny",
            "inventory_net_cny",
            "source_ref",
        ],
        ar_rows,
    )

    write_lf_csv(
        OUT_DIR / "huandong_spinoff_and_reducer_segment_002472.csv",
        [
            "record_type",
            "period",
            "metric_scope",
            "revenue_cny",
            "cost_cny",
            "gross_margin_pct",
            "minority_profit_cny",
            "parent_np_cny",
            "huandong_standalone_np_cny",
            "note",
            "source_ref",
        ],
        hd_rows,
    )

    write_lf_csv(
        OUT_DIR / "route1_findings.csv",
        [
            "security_id",
            "stock_name",
            "route1_topic",
            "prior_pool_stance_1202",
            "updated_route1_stance",
            "key_fact_summary",
            "core_risk_or_divergence",
            "required_reentry_or_validation_trigger",
            "record_nature",
        ],
        findings_rows,
    )

    # ------------------------------------------------------------------
    # 5. ROUTE1_REPORT.md
    # ------------------------------------------------------------------
    report_md = f"""# 2026-12-02 三季报基线「路线1」专项深挖报告（4 家重点分歧核验）

- 生成时点（`fixed_now`）：`{fixed_now}`
- 所属基线：`2026-12-02` 轻量聚焦基线（独立目录 `runs/baselines/20261202_q3/deep_dive_route1/`，**未改动** `2026-10-25` 旧基线及 `#53 OPEN` 状态）
- 核验范围：
  1. `BJ:920593` 鼎智科技：证监会立案进展、高管换届与员工持股平台减持、赛仑特并表拆解；
  2. `SZ:300503` 昊志机电 & `SZ:301510` 固高科技：高盈利低回款（`M08` 偏低）的账龄、坏账计提、票据背书与信用政策诊断；
  3. `SZ:002472` 双环传动：环动科技终止科创板分拆后的权益保留、透明度变化与“减速器及其他”分部表现。

---

## 一、 核心结论总览（事实 vs 研究判断）

| 标的 | 12-02 初始定位 | 路线1调整后定位 | 核心事实（官方原文依据） | 研究判断与观察触发器 |
| --- | --- | --- | --- | --- |
| **鼎智科技 (`BJ:920593`)** | 核心池 `CORE_R04` | **降级为治理观察 `GOVERNANCE_WATCH / HOLD`** | 11-04 实控人苏达、11-25 公司（`0102026045号`）及前董事长华荣伟（`0102026044号`）接连被证监会立案；H1 营收增量 `64.86%` 来自并表赛仑特。 | 三方同时被立案且处罚结果 `UNKNOWN`，暂停保留核心池权重；等待结案无重大违法及 2026 年报内生增长确认。 |
| **昊志机电 (`SZ:300503`)** | `CORE_R04`（待验应收） | **维持核心池，设回款与质押监控** | 9M 收现比 `59.10%`、`M08=0.1926`；应收净额年初至今 `+49.74%` 至 `11.61亿`；H1 `>3年` 账龄 `1.01亿` 与单项计提 `1.07亿`（已提 `96.97%`）主要反映历史遗留坏账；H1 末尚未到期已背书/贴现终止确认应收款项融资余额 `3.21亿`（实际支付供应商金额 `UNKNOWN`）；Q3 信用减值 `+30.33%`、实控人质押率 `36.02%`。 | **[研究判断/假设]** 营收 `+60.90%` 扩表占款叠加票据背书假设可部分解释低收现比，非新发大额坏账失控；跟踪年报 `1年内` 账龄（`97.62%` 组合基盘）向 `1-2年` 迁徙情况与收现比修复。 |
| **固高科技 (`SZ:301510`)** | `CORE_R04`（待验应收） | **核心池预警观察（现金回款实质弱于昊志）** | 9M `M08=0.0602`（H1 OCF 为负 `-82万`）；收现比由 FY24 `76.29%` 连降至 Q3 单季 `52.82%`；H1 末尚未到期终止确认票据仅 `5,083万`；Q3 季报（PDF 第3页）披露应收 `+46.31%` 系“**营收增长及信用政策变化**”（方向 `UNKNOWN`），叠加存货 `+82.45%`、应收票据 `+79.52%`。 | **[研究判断/假设]** 低收现比叠加未知方向的信用政策变化（假设可能涉账期调整）与高库存占用，回款质量风险明显高于昊志机电；若年底未见现金回笼则降出核心池。 |
| **双环传动 (`SZ:002472`)** | `CORE_R04` 压舱石 | **维持核心压舱石（不摊薄61.29%权益+现金流稳健，透明度下降）** | 09-04 公告终止环动科技科创板分拆（09-21 股东会中小股东 `99.8303%` 通过）；环动科技仍 100% 合并且母公司保留 `61.29%` 经济权益不被 IPO 稀释；因 `15%` 三项同时超标门槛（未披露具体未达项 `UNKNOWN`），环动单体利润 `UNKNOWN`；`减速器及其他` H1 毛利率升至 `47.48%`（`+2.12pp`）。 | **[研究判断]** 终止分拆短期减少资本催化与单体透明度，但保留合并现金创造力（9M `M08=1.55x`）与机器人权益完整性，12-02 市值对应 2026E Base 扣非净利假设（`12.30亿`）`28.51x PE`，维持核心压舱石。 |

---

## 二、 专题 1：鼎智科技 (`BJ:920593`) 公司治理与外延并表核验

### 1. 证监会立案时间线与关联治理结构（全部引用官方公告原文）
1. **2026-11-04（`2026-100`）**：实际控制人、董事**苏达**收到中国证监会《立案告知书》，案由为“涉嫌信息披露、减持违法违规”。
2. **2026-11-25（`2026-104`）**：上市公司（`证监立案字0102026045号`，涉嫌信息披露违法违规）及前任董事长**华荣伟**（`证监立案字0102026044号`，涉嫌信息披露、减持违法违规）同日被证监会立案。截至 `2026-12-02`，调查尚未结案，最终行政处罚或整改结论为 **`UNKNOWN`**。
3. **家族治理与换届脉络（`2026-087` & `2026H1`）**：公司控股股东为江苏雷利（苏建国、苏达为实控人），华荣伟系江苏雷利总裁、董事且为苏达母亲的兄弟。`2026-08-27` 第三届董事会换届中，华荣伟之子**华盛**（1990年11月生，直接持股 `0` 股，江苏雷利董事）接任董事长。
4. **此前员工持股平台减持记录**：
   - `2025-04-28~29`（`2025-052`）：常州鼎惠减持 `864,660` 股（`0.6431%`），均价约 `45.00-48.57` 元，套现 `3,992.83` 万元并清仓；
   - `2026-01-05~09`（`2026-002`）：常州鼎利（GP 为总经理丁泉军，本人持股 `17.7300%`）减持 `2,235,808` 股（`1.1749%`），均价 `36-37.53` 元，套现 `8,143.54` 万元，剩 `0.5434%`。
   - **合规审慎提示**：公告并未把已披露的员工持股平台减持直接等同于苏达/华荣伟被立案的具体违规行为，具体违规事实以证监会后续调查结论为准，当前统一标注 `UNKNOWN`。

### 2. 并表贡献与内生增长拆分（验证“增收不增利+毛利率下移”）
- `2025-09-12`（`2025-146`）：现金 `10,082.19` 万元收购东莞赛仑特 `51%` 股权（整体估值 `1.98` 亿元），`2025年12月` 起并表；
- `2026H1` 营收 `19,631.15` 万元（同比 `+58.92%` / `+7,278.01` 万元），其中赛仑特新增并表营收 **`4,720.66` 万元（占同比增量的 `64.86%`）**，扣除赛仑特后原口径营收同比增长约 `20.7%`；同期综合毛利率 `45.91%`（低毛利直流电机及传动部件占比提高），9M 进一步降至 `43.49%`（同比 `-7.09pp`），9M 虽实现净利 `+26.23%`，但 Q3 单季 OCF 转微负（`-58.98` 万元）。
- **结论**：鉴于治理层核心主体（实控人+前董事长+公司）同时涉信息披露与减持立案调查，叠加业绩增速高度依赖并表与低毛利放量，**将 `BJ:920593` 由核心池降级至 `GOVERNANCE_WATCH / HOLD`**。

---

## 三、 专题 2：昊志机电 (`SZ:300503`) vs 固高科技 (`SZ:301510`) 回款质量对比诊断

| 核心财务与信用指标 | 昊志机电 (`SZ:300503`) | 固高科技 (`SZ:301510`) | 对比结论 |
| --- | --- | --- | --- |
| **FY2024 收现比（销售收现/营收）** | `69.74%` | `76.29%` | 2024 年均属合理区间（固高略优） |
| **FY2025 收现比** | `61.32%` | `63.27%` | 2025 年固高开始显著下滑（`-13.02pp`） |
| **2026H1 收现比 / M08** | `59.64%` / `0.2222` | `57.46%` / **`-0.0098`** | 固高 H1 OCF 为负（`-82.41万`） |
| **2026 9M 收现比 / M08** | `59.10%` / `0.1926` | `55.63%` / **`0.0602`** | 固高 9M OCF 仅 `905万` vs 净利 `1.50亿` |
| **2026Q3 单季收现比 / M08** | `58.16%` / `0.1440` | **`52.82%`** / `0.1481` | 固高 Q3 单季收现比继续下行至 `52.82%` |
| **H1 期末应收余额及 1 年内占比** | `11.83亿` / `89.27%`（组合内 `97.62%`） | `4.16亿` / `85.81%`（组合内 `88.42%`） | 昊志组合内账龄更短（`97.62%` 在 1 年内） |
| **账龄组合 `<=1年` 坏账计提率（9M/Q3 未披露记 `UNKNOWN`）** | H1 `3.00%`（9M/Q3 `UNKNOWN`） | H1 `5.00%`（9M/Q3 `UNKNOWN`） | 固高 H1 常规组合计提比例高于昊志；三季报不披露账龄计提率 |
| **单项计提坏账与 `>3年` 账龄（H1 P104-105）** | 单项 `1.07亿`（已提 `96.97%`；如远洋翔瑞 `6,961万`、嘉泰 `1,409万`）；另 `>3年` 账龄 `1.01亿` | 单项 `1,636万`（已提 `77.90%`；如金石机器人 `1,357万` 提 `73.35%`）；另 `>3年` 账龄 `1,019万` | 昊志单项计提金额 `1.07亿` 高度对应历史坏账，而非新增大额恶化 |
| **H1 末尚未到期已背书/贴现终止确认应收款项融资** | **`3.21亿`**（P109 资产负债表日余额，含数字债权凭证 `8,609万`） | `5,083万`（P109 资产负债表日余额） | 财报仅披露期末未到期余额；当期直接支付供应商规模及对收现比的实际抵消额 `UNKNOWN` |
| **Q3 年初至今存货 & 票据 & 信用减值变动** | 应收净 `+49.74%`、存货 `+40.18%`、信用减值 `-1,110万` (`+30.33%`) | 应收净 `+46.31%`、**存货 `+82.45%`**、票据 `+79.52%`、信用减值 `+126.03%` | 固高 Q3 PDF p.3 称应收增长系“**营收增长及信用政策变化**”（方向 `UNKNOWN`） |

### 核心拆解结论
1. **昊志机电 (`SZ:300503`)**：
   - **事实**：H1 `>3年` 账龄余额 `10,055.85万`（含 `>5年` `8,698.92万`）；按单项计提余额 `10,737.96万` 已计提 **`96.97%`**（`10,412.64万`，主要为早年客户远洋翔瑞 `6,960.94万` 100%、嘉泰数控 `1,408.87万` 100% 等）。H1 营收 `+65.86%` 扩张下，正常账龄组合（`1年内` 占 `97.62%`）推高期末应收净额至 `10.39亿`（Q3 续增至 `11.61亿`）；另 H1 P109 披露资产负债表日尚未到期的已背书/贴现终止确认应收款项融资期末余额为 `3.21亿`（其中直接支付供应商且抵消经营收现的累计规模在季报/半年报中未定量披露：`UNKNOWN`）。
   - **研究判断/风险监控**：扩表占款可由事实部分解释低回款，而“票据背书替代现金支付”仅作为待定量验证的**研究假设**；需紧盯两项事实黄灯——Q3 信用减值损失同比 `+30.33%`（公告称“部分客户未按期付款”）以及实控人汤秀清 H1 末 `36.02%` 股权质押率。
2. **固高科技 (`SZ:301510`)**：
   - **事实**：H1 末尚未到期终止确认票据余额仅 `5,083万`（显著低于昊志的 `3.21亿`）；收现比由 FY24 `76.29%` 连滑至 FY25 `63.27%`、H1 `57.46%`、9M `55.63%` 及 Q3 单季 `52.82%`；Q3 季报（PDF 第3页）披露应收账款 `+46.31%` 系“**营收增长及信用政策变化**”（公告未说明政策调整方向，记 `UNKNOWN`），叠加存货年初至今激增 **`+82.45%`** 至 `2.65亿`（9M 营收增 `+72.73%`）、1-3 年账龄占比高于昊志（`11.74%` vs `2.23%`）。
   - **研究假设与结论**：在低票据终止确认余额的背景下，若“信用政策变化”确实指向对客户账期有所放宽（**研究假设**，需年报验证），则其盈利含金量与存货/应收占款风险**显著高于昊志机电**。

---

## 四、 专题 3：双环传动 (`SZ:002472`) 环动科技终止分拆影响评估

1. **事件合规流程闭环**：`2023-09-25` 筹划分拆 -> `2024-03` 董事会/股东会审议 -> `2024-11-25` 上交所科创板受理（`上证科审﹝2024﹞375号`）-> `2026-09-03/04` 董事会公告终止分拆并撤回申请文件（理由：“目前市场环境较本次分拆上市事项筹划之初发生较大变化，为统筹安排环动科技业务发展和资本运作规划”）-> `2026-09-21/22` 临时股东会高票通过（实控人回避 `117,209,672` 股，出席中小股东同意率 **`99.8303%`**）。
2. **为何年报/半年报中看不到环动科技单体净利润（`UNKNOWN`）**：双环传动在 `2025` 年报（P97）与 `2026H1` 半年报（P60）明确规定“资产总额/收入总额/利润总额同时超过集团 `15%`”方认定为重要子公司/重要非全资子公司；公告并未逐项说明环动科技具体未达到哪几项 `15%` 门槛（具体未达标分项 `UNKNOWN`），导致定期报告不强制披露其单体报表（单体盈利记 `UNKNOWN`）。
3. **可验证替代观测维度**：
   - **“减速器及其他”分部高景气且毛利率居首**：H1 2026 实现营收 `4.40亿`（同比 `+26.18%`），成本 `2.31亿`，**毛利率 `47.48%`（同比 `+2.12pp`，对比 FY24 `29.12%`、H1 2025 `45.36%`、FY25 `38.47%`）**，显著高于乘用车齿轮（`23.48%`）及集团综合毛利率（`26.77%`）；
   - **合并少数股东损益回暖（Q3 PDF p.8）**：FY25 少数股东损益 `6,376万`（`+95.03%`），9M 2026 为 `5,718万`（`+5.83%`），其中 Q3 单季衍生 `2,195万`（同比 `+34.91%`，需注意该项同时包含浙江环驱 `55%`、三多乐 `55%` 等非全资子公司，不可直接等同于环动科技单体利润）。
4. **权益归属与估值假设定位**：终止分拆后，环动科技依然 `100%` 纳入双环传动合并报表，更重要的是**母公司股东保留 `61.29%` 归母经济权益不被科创板 IPO 发行新股摊薄**（其余 `38.71%` 归属少数股东）；短期代价是失去独立平台估值催化与问询函级高频披露。集团整体 9M OCF `14.27亿`（`M08=1.55x`），`2026-12-02` 收盘总市值 `350.71亿` 对应父基线 **`2026E 情景基准（Base）预测扣非净利假设（12.30亿元）` 的隐含 PE 为 `28.51x`**（情景假设指标，非历史实际 PE），**维持核心压舱石 `CORE_R04` 定位不变**。

---

*免责声明：本报告仅基于巨潮资讯网官方公告原文及已有验收基线做客观数据拆解与风险体检，不构成任何目标价预测、买卖建议或收益承诺。*
"""

    write_lf_text(OUT_DIR / "ROUTE1_REPORT.md", report_md)

    # ------------------------------------------------------------------
    # 6. Manifest & SELF_CHECK Review JSON
    # ------------------------------------------------------------------
    input_paths = [
        "runs/baselines/20261202_q3/deep_dive_route1/notice_inventory.csv",
        "runs/baselines/20261202_q3/deep_dive_route1/fetch_route1_notices.py",
        "runs/baselines/20261202_q3/q3_financials_14co.csv",
        "runs/baselines/20261202_q3/q3_health_check_14co.csv",
        "runs/baselines/20261202_q3/valuation_scenarios_20261202.csv",
        "runs/baselines/20261202_q3/market_price_snapshot_20261202.json",
    ]
    deliv_paths = [
        "runs/baselines/20261202_q3/deep_dive_route1/ROUTE1_REPORT.md",
        "runs/baselines/20261202_q3/deep_dive_route1/ar_quality_comparison_300503_301510.csv",
        "runs/baselines/20261202_q3/deep_dive_route1/dingzhi_governance_timeline_920593.csv",
        "runs/baselines/20261202_q3/deep_dive_route1/huandong_spinoff_and_reducer_segment_002472.csv",
        "runs/baselines/20261202_q3/deep_dive_route1/route1_findings.csv",
        "runs/baselines/20261202_q3/deep_dive_route1/step_route1_build.py",
        "runs/baselines/20261202_q3/deep_dive_route1/step_route1_verify.py",
    ]

    # Normalize step_route1_build.py and step_route1_verify.py to LF before hashing
    for sp in [OUT_DIR / "step_route1_build.py", OUT_DIR / "step_route1_verify.py"]:
        if sp.exists():
            raw = sp.read_bytes()
            if b"\r\n" in raw or raw.startswith(b"\xef\xbb\xbf"):
                if raw.startswith(b"\xef\xbb\xbf"):
                    raw = raw[3:]
                write_lf_bytes(sp, raw)

    inputs_meta = []
    for rel in input_paths:
        b = read_lf_bytes(ROOT / rel)
        inputs_meta.append({"path": rel, "bytes": len(b), "sha256": sha256_bytes(b)})

    delivs_meta = []
    for rel in sorted(deliv_paths):
        b = (ROOT / rel).read_bytes()
        delivs_meta.append({"path": rel, "bytes": len(b), "sha256": sha256_bytes(b)})

    root_digest = sha256_bytes(
        "\n".join(f"{d['path']}:{d['sha256']}" for d in sorted(delivs_meta, key=lambda x: x["path"])).encode("utf-8")
    )

    manifest = {
        "artifact": "ROUTE1_DEEP_DIVE_20261202_MANIFEST",
        "baseline_date": "2026-12-02",
        "target_companies": sorted(ROUTE1_TARGETS),
        "fixed_now": fixed_now,
        "review_nature": "SELF_CHECK",
        "manifest_root_digest": root_digest,
        "input_count": len(inputs_meta),
        "deliverable_count": len(delivs_meta),
        "inputs": inputs_meta,
        "deliverables": delivs_meta,
    }
    write_lf_text(OUT_DIR / "manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")

    review = {
        "artifact": "ROUTE1_DEEP_DIVE_20261202_REVIEW",
        "review_nature": "SELF_CHECK",
        "fixed_now": fixed_now,
        "issue_53_touched": False,
        "issue_53_status": "OPEN",
        "old_baseline_untouched": True,
        "parent_baseline_accepted_untouched": True,
        "manifest_root_digest": root_digest,
        "target_companies": sorted(ROUTE1_TARGETS),
        "notes": "Self-check metadata only; independent external audit must be executed via local Codex on a clean detached worktree.",
    }
    write_lf_text(OUT_DIR / "review.json", json.dumps(review, ensure_ascii=False, indent=2) + "\n")
    print(f"Built Route-1 artifacts cleanly. manifest_root_digest={root_digest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
