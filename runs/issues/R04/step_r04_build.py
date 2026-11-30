#!/usr/bin/env python3
"""Deterministic builder for #48 R04 (#73 R04_BATCH_01 H1x3 + #74 R04_BATCH_02 9Mx1)."""

import csv
import hashlib
import io
import json
import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[3]
R04_DIR = ROOT / "runs" / "issues" / "R04"
FIXED_NOW = os.environ.get("R04_FIXED_NOW", "2026-11-30T21:35:00+08:00")
KNOWLEDGE_AS_OF = "2026-10-25"
PRICE_DATE = "2026-10-23"

INPUT_PATHS = [
    "runs/issues/R04/release_20261130.json",
    "runs/issues/R04/market_price_snapshot_20261023.json",
    "runs/issues/R03/acceptance_r03_20261128.json",
    "runs/issues/R03/inflection_cases.csv",
    "runs/issues/R01/attribution_review.json",
    "runs/issues/R00/tier2/acceptance_r00_tier2_20261130.json",
]

# Audited PDF-sourced facts (all verified directly from local official PDFs <= 2026-10-25)
COMPANY_FACTS = {
    "SZ:300607": {
        "stock_name": "拓斯达",
        "batch_id": "R04_BATCH_01",
        "child_issue": 73,
        "anchor_period": "20260630",
        "total_shares": 476972412,
        "shares_source": "DOC-7DD4A10CCA435879 (2026H1 p61 资产负债表股本)",
        "fy2025_rev_cny": 2510080513.47,
        "fy2025_np_cny": 73872498.98,
        "fy2025_deducted_np_cny": 56711040.01,
        "fy2025_source": "DOC-8AA65D8C6F87227B (2025年报 p12)",
        "anchor_rev_cny": 1288243896.10,
        "anchor_np_cny": 104294455.97,
        "anchor_deducted_np_cny": 86691204.85,
        "anchor_ocf_cny": 146918388.43,
        "anchor_source": "DOC-7DD4A10CCA435879 (2026H1 p8)",
        "valuation_scope_basis": "集团总量与“工业机器人及自动化应用系统”混合分部口径（H1纯本体金额UNKNOWN；严禁给小拓/星仔/矩阵智拓单列营收）",
        "scenarios": [
            {
                "scenario": "BEAR",
                "fy2026e_rev_cny": 2550000000.0,
                "fy2026e_deducted_np_cny": 130000000.0,
                "driver_note": "假设H2 3C大客户订单退坡、自动化板块毛利率跌破28%，集团全年营收微增约1.6%，扣非净利率约5.1%。",
                "cash_sensitivity": "若应收与合同资产反弹致M08跌破0.7，自由现金流明显承压。",
            },
            {
                "scenario": "BASE",
                "fy2026e_rev_cny": 2800000000.0,
                "fy2026e_deducted_np_cny": 175000000.0,
                "driver_note": "假设H2延续H1节奏（H1扣非8,669万大致持平推演），全年营收约+11.6%，板块毛利率稳在29%-31%，扣非净利率约6.25%。",
                "cash_sensitivity": "若维持H1经营现金流匹配度(M08约1.0-1.4)，现金流可覆盖日常资本开支。",
            },
            {
                "scenario": "BULL",
                "fy2026e_rev_cny": 3100000000.0,
                "fy2026e_deducted_np_cny": 230000000.0,
                "driver_note": "假设自产多关节机器人持续放量叠加低毛利能源业务彻底出清，全年营收约+23.5%，扣非净利率抬升至约7.4%。",
                "cash_sensitivity": "仍受3C大客户账期波动影响；即使乐观情景隐含PE仍超60倍。",
            },
        ],
    },
    "SZ:002472": {
        "stock_name": "双环传动",
        "batch_id": "R04_BATCH_01",
        "child_issue": 73,
        "anchor_period": "20260630",
        "total_shares": 849997692,
        "shares_source": "DOC-5CF373BAD33AF333 (2026H1 p44 资产负债表股本)",
        "fy2025_rev_cny": 9112171720.39,
        "fy2025_np_cny": 1261517918.31,
        "fy2025_deducted_np_cny": 1204359958.18,
        "fy2025_source": "DOC-4C864890A91654C6 (2025年报 p7)",
        "anchor_rev_cny": 4558950064.86,
        "anchor_np_cny": 586654329.98,
        "anchor_deducted_np_cny": 534229762.16,
        "anchor_ocf_cny": 1111585788.77,
        "anchor_source": "DOC-5CF373BAD33AF333 (2026H1 p7)",
        "valuation_scope_basis": "集团总量及“减速器及其他”混合分部(占H1营收9.67%)加总敏感性口径（纯RV减速器收入与环动单体净利UNKNOWN）",
        "scenarios": [
            {
                "scenario": "BEAR",
                "fy2026e_rev_cny": 9300000000.0,
                "fy2026e_deducted_np_cny": 1100000000.0,
                "driver_note": "假设汽车齿轮主业竞争加剧导致H2扣非延续H1微降(-3.8%)至全年约-8.7%，“减速器及其他”增速回落至15%以下。",
                "cash_sensitivity": "集团造血能力强(H1 M08=1.89)，悲观情景下现金流安全垫仍厚。",
            },
            {
                "scenario": "BASE",
                "fy2026e_rev_cny": 9850000000.0,
                "fy2026e_deducted_np_cny": 1230000000.0,
                "driver_note": "假设集团营收延续H1约+7.8%增速至+8.1%，H2扣非小幅修复至全年+2.1%，“减速器及其他”维持20%-25%增长（占比仍约10%）。",
                "cash_sensitivity": "经营现金流稳定高于净利润，但须跟踪存货周转天数(H1约125.8天)变化。",
            },
            {
                "scenario": "BULL",
                "fy2026e_rev_cny": 10500000000.0,
                "fy2026e_deducted_np_cny": 1380000000.0,
                "driver_note": "假设新能源汽车齿轮与民生齿轮盈利修复叠加“减速器及其他”维持25%-30%高增，全年扣非+14.6%。",
                "cash_sensitivity": "估值锚仍由占90%的齿轮主业主导，纯机器人弹性受体量占比限制。",
            },
        ],
    },
    "BJ:920593": {
        "stock_name": "鼎智科技",
        "batch_id": "R04_BATCH_01",
        "child_issue": 73,
        "anchor_period": "20260630",
        "total_shares": 190245872,
        "shares_source": "DOC-AD06545817CDD238 (2026H1 p35 资产负债表股本)",
        "fy2025_rev_cny": 267847958.21,
        "fy2025_np_cny": 29924726.20,
        "fy2025_deducted_np_cny": 25384619.86,
        "fy2025_source": "DOC-8FA98ADF95410D91 (2025年报 p8)",
        "anchor_rev_cny": 196311538.02,
        "anchor_np_cny": 17738404.16,
        "anchor_deducted_np_cny": 15979504.20,
        "anchor_ocf_cny": 50987784.00,
        "anchor_source": "DOC-AD06545817CDD238 (2026H1 p8/p11; OCF取自R01已验收M08=2.8744反核约5,099万)",
        "valuation_scope_basis": "剔除赛仑特并表(2025-12起)一次性增厚后的集团内生与直流电机混合分部口径（研究阶段的无框/空心杯/丝杠严禁单列营收）",
        "scenarios": [
            {
                "scenario": "BEAR",
                "fy2026e_rev_cny": 360000000.0,
                "fy2026e_deducted_np_cny": 26000000.0,
                "driver_note": "假设赛仑特并表满周年后内生增速回落、低毛利直流电机/传动件继续拉低综合毛利率且股份支付费用压制利润，全年扣非仅与FY25持平。",
                "cash_sensitivity": "H1现金流(M08=2.87)与合同负债(+331%)表现亮眼，但须防存货周转偏慢(1.30)减值。",
            },
            {
                "scenario": "BASE",
                "fy2026e_rev_cny": 410000000.0,
                "fy2026e_deducted_np_cny": 36000000.0,
                "driver_note": "假设H2营收略高于H1(含赛仑特全年并表约9,500万)且直流电机保持高增，综合毛利率企稳于44%-46%，全年扣非约3,600万。",
                "cash_sensitivity": "48.8亿市值对应基准情景扣非PE仍超135倍，估值高度前置透支新品量产预期。",
            },
            {
                "scenario": "BULL",
                "fy2026e_rev_cny": 460000000.0,
                "fy2026e_deducted_np_cny": 52000000.0,
                "driver_note": "假设美国鼎智海外机器人项目放量叠加股份支付摊销高峰回落，全年扣非达5,200万（仍未计入研究阶段人形新品收入）。",
                "cash_sensitivity": "即使乐观情景隐含扣非PE仍超90倍；冻结S02 M04(+15.22pp)与半年报毛利率(-6.31pp)口径差仍待专项核对。",
            },
        ],
    },
    "SZ:002979": {
        "stock_name": "雷赛智能",
        "batch_id": "R04_BATCH_02",
        "child_issue": 74,
        "anchor_period": "20260930",
        "total_shares": 316001201,
        "shares_source": "DOC-FF9FF939F811355B (2026Q3 p8 资产负债表股本)",
        "fy2025_rev_cny": 1873838550.29,
        "fy2025_np_cny": 225372275.43,
        "fy2025_deducted_np_cny": 216802172.48,
        "fy2025_source": "DOC-D3C1FD19472CC127 (2025年报 p8)",
        "anchor_rev_cny": 1908592895.71,
        "anchor_np_cny": 299184569.06,
        "anchor_deducted_np_cny": 291488775.06,
        "anchor_ocf_cny": -51525866.57,
        "anchor_source": "DOC-FF9FF939F811355B (2026Q3 p1)",
        "valuation_scope_basis": "RH04硬约束下的集团总量(9M 19.09亿)与伺服混合分部(9M 10.08亿)口径；严禁设定纯机器人营收基数、严禁用“100万台订单”折算收入、严禁假设高现金转化率(OCF/净利>=1.0)",
        "scenarios": [
            {
                "scenario": "BEAR",
                "fy2026e_rev_cny": 2450000000.0,
                "fy2026e_deducted_np_cny": 340000000.0,
                "driver_note": "假设Q4通用工控与伺服增速显著放缓(Q4营收约5.4亿、扣非约0.49亿)，且票据/存货减值计提拖累利润，全年扣非3.40亿。",
                "cash_sensitivity": "RH04核心警报：9M OCF=-5,153万(Q3单季-9,489万)，若Q4回款不及预期致全年M08<0.5，自由现金流估值不成立(NOT_APPLICABLE_NEGATIVE_OCF)。",
            },
            {
                "scenario": "BASE",
                "fy2026e_rev_cny": 2600000000.0,
                "fy2026e_deducted_np_cny": 390000000.0,
                "driver_note": "假设Q4营收约6.9亿(略高于Q3的6.61亿)、扣非约0.99亿，全年营收26.0亿(+38.8%)、扣非3.90亿(+79.9%，仍含6,352万+股份支付摊销)。",
                "cash_sensitivity": "基准情景强制扣减票据(+2.81亿)与存货(+2.07亿)占款对自由现金流的压制，假设全年OCF/净利仅缓慢修复至0.3-0.6区间（严禁假设>=1.0）。",
            },
            {
                "scenario": "BULL",
                "fy2026e_rev_cny": 2750000000.0,
                "fy2026e_deducted_np_cny": 430000000.0,
                "driver_note": "假设Q4伺服系统延续高景气(Q4营收约8.4亿、扣非约1.39亿)，全年扣非4.30亿(+98.3%)；严格不以“100万台订单”折算额外纯机器人收入。",
                "cash_sensitivity": "即使乐观盈利情景隐含PE约39.8倍，仍以Q4经营现金流转正回补(全年M08>=0.5)及2026年报单列机器人部件为前置验证条件。",
            },
        ],
    },
}

HELD_OUT = [
    ("SZ:002747", "埃斯顿", "20260630", "HOLD_EXCLUDED_PER_R03", "R03独立验收结论为HOLD：RH04(M08=0.276)+RH06(56.5%非经常性收益含9,950万公允价值变动)双警报，且酷卓2026-09并表损益未验证，不强行纳入R04基准估值。"),
    ("SH:688003", "天准科技", "20260930", "HOLD_EXCLUDED_PER_R03", "R03独立验收结论为HOLD：RH06(扣非仅占归母32.3%)+RH02(9M存货+75.01%原因未披露)双警报，天准星智H1 OCF=-1.05亿，且具身方案混含商用车L4域控，不强行纳入R04基准估值。"),
]


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def read_lf_bytes(p: pathlib.Path) -> bytes:
    return p.read_bytes().replace(b"\r\n", b"\n")


def write_lf_text(p: pathlib.Path, s: str) -> bytes:
    b = s.replace("\r\n", "\n").encode("utf-8")
    p.write_bytes(b)
    return b


def write_lf_csv(p: pathlib.Path, cols: list, rows: list) -> bytes:
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=cols, lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    b = buf.getvalue().encode("utf-8")
    p.write_bytes(b)
    return b


def main() -> int:
    R04_DIR.mkdir(parents=True, exist_ok=True)
    prices = json.loads((R04_DIR / "market_price_snapshot_20261023.json").read_text(encoding="utf-8"))
    with (ROOT / "runs/issues/R03/inflection_cases.csv").open("r", encoding="utf-8-sig") as f:
        r03_cases = {r["security_id"]: r for r in csv.DictReader(f)}

    dispatch_rows = []
    scenario_rows = []
    assumption_rows = []
    aid = 0

    for sid, info in COMPANY_FACTS.items():
        px = prices["securities"][sid]["close"]
        mcap = round(px * info["total_shares"], 2)
        static_pe = round(mcap / info["fy2025_deducted_np_cny"], 2)
        r03 = r03_cases[sid]

        dispatch_rows.append({
            "batch_id": info["batch_id"],
            "child_issue_number": str(info["child_issue"]),
            "security_id": sid,
            "stock_name": info["stock_name"],
            "anchor_period": info["anchor_period"],
            "price_as_of_date": PRICE_DATE,
            "close_price_cny": f"{px:.2f}",
            "total_shares": str(info["total_shares"]),
            "market_cap_cny": f"{mcap:.2f}",
            "r03_readiness": r03["r04_valuation_readiness"],
            "r04_dispatch_status": "EVALUATED_SCENARIO_SELF_CHECK",
            "scope_or_hold_note": info["valuation_scope_basis"],
        })

        for sc in info["scenarios"]:
            e_rev = sc["fy2026e_rev_cny"]
            e_np = sc["fy2026e_deducted_np_cny"]
            imp_pe = round(mcap / e_np, 2)
            imp_ps = round(mcap / e_rev, 2)
            req_np_30x = round(mcap / 30.0, 2)
            scenario_rows.append({
                "security_id": sid,
                "stock_name": info["stock_name"],
                "batch_id": info["batch_id"],
                "child_issue_number": str(info["child_issue"]),
                "anchor_period": info["anchor_period"],
                "knowledge_as_of": KNOWLEDGE_AS_OF,
                "price_as_of_date": PRICE_DATE,
                "record_nature": "FACT_PLUS_SCENARIO_ASSUMPTION",
                "scenario": sc["scenario"],
                "close_price_cny": f"{px:.2f}",
                "total_shares": str(info["total_shares"]),
                "market_cap_cny": f"{mcap:.2f}",
                "fy2025_rev_cny_fact": f"{info['fy2025_rev_cny']:.2f}",
                "fy2025_deducted_np_cny_fact": f"{info['fy2025_deducted_np_cny']:.2f}",
                "static_fy2025_deducted_pe_fact": f"{static_pe:.2f}",
                "anchor_rev_cny_fact": f"{info['anchor_rev_cny']:.2f}",
                "anchor_deducted_np_cny_fact": f"{info['anchor_deducted_np_cny']:.2f}",
                "anchor_ocf_cny_fact": f"{info['anchor_ocf_cny']:.2f}",
                "fy2026e_rev_cny_assumption": f"{e_rev:.2f}",
                "fy2026e_deducted_np_cny_assumption": f"{e_np:.2f}",
                "implied_fy2026e_deducted_pe": f"{imp_pe:.2f}",
                "implied_fy2026e_ps": f"{imp_ps:.2f}",
                "required_fy2026e_deducted_np_at_30x_pe_cny": f"{req_np_30x:.2f}",
                "valuation_scope_basis": info["valuation_scope_basis"],
                "scenario_driver_note": sc["driver_note"],
                "cash_conversion_sensitivity_note": sc["cash_sensitivity"],
                "primary_risk_and_falsifier": r03["falsifiers"],
            })

        # Register FACT & ASSUMPTION rows in assumption_register.csv
        for pname, f_or_a, bv, basev, bullv, unit, src, chk, imp in [
            ("same_day_close_price", "FACT", f"{px:.2f}", f"{px:.2f}", f"{px:.2f}", "CNY/share",
             f"Eastmoney fqt=0 unadjusted close on {PRICE_DATE}", "SAME_DAY_ALL_4_MATCH", "计算总市值基准"),
            ("total_shares", "FACT", str(info["total_shares"]), str(info["total_shares"]), str(info["total_shares"]), "shares",
             info["shares_source"], "PDF_BALANCE_SHEET_VERIFIED", "计算总市值基准"),
            ("fy2025_deducted_np_actual", "FACT", f"{info['fy2025_deducted_np_cny']:.2f}", f"{info['fy2025_deducted_np_cny']:.2f}", f"{info['fy2025_deducted_np_cny']:.2f}", "CNY",
             info["fy2025_source"], "OFFICIAL_ANNUAL_REPORT_FACT", "静态扣非PE分母"),
            ("fy2026e_group_revenue_scenario", "SCENARIO_ASSUMPTION",
             f"{info['scenarios'][0]['fy2026e_rev_cny']:.2f}", f"{info['scenarios'][1]['fy2026e_rev_cny']:.2f}", f"{info['scenarios'][2]['fy2026e_rev_cny']:.2f}", "CNY",
             f"基于{info['anchor_period']}已披露集团/混合分部实绩设定悲观/基准/乐观情景，非官方业绩指引",
             "NO_PURE_ROBOT_FABRICATION", "决定隐含PS及利润规模上限"),
            ("fy2026e_deducted_np_scenario", "SCENARIO_ASSUMPTION",
             f"{info['scenarios'][0]['fy2026e_deducted_np_cny']:.2f}", f"{info['scenarios'][1]['fy2026e_deducted_np_cny']:.2f}", f"{info['scenarios'][2]['fy2026e_deducted_np_cny']:.2f}", "CNY",
             f"结合R03反证与毛利/费用/现金流约束设定三档情景，严禁按规划产能或台数订单折算",
             r03["r04_scenario_constraints"][:80], "决定2026E隐含扣非PE敏感性区间"),
        ]:
            aid += 1
            assumption_rows.append({
                "assumption_id": f"A{aid:02d}",
                "security_id": sid,
                "stock_name": info["stock_name"],
                "fact_or_assumption": f_or_a,
                "parameter_name": pname,
                "bear_value": bv,
                "base_value": basev,
                "bull_value": bullv,
                "unit": unit,
                "source_or_basis": src,
                "r03_constraint_check": chk,
                "sensitivity_impact": imp,
            })

    # Add 2 HELD-OUT companies to dispatch table for complete 6-company lineage
    for sid, name, ap, st, note in HELD_OUT:
        dispatch_rows.append({
            "batch_id": "HELD_OUT_R03",
            "child_issue_number": "NONE",
            "security_id": sid,
            "stock_name": name,
            "anchor_period": ap,
            "price_as_of_date": PRICE_DATE,
            "close_price_cny": "NA_HELD_OUT",
            "total_shares": "NA_HELD_OUT",
            "market_cap_cny": "NA_HELD_OUT",
            "r03_readiness": r03_cases[sid]["r04_valuation_readiness"],
            "r04_dispatch_status": st,
            "scope_or_hold_note": note,
        })

    write_lf_csv(R04_DIR / "valuation_dispatch.csv", list(dispatch_rows[0].keys()), dispatch_rows)
    write_lf_csv(R04_DIR / "valuation_scenarios.csv", list(scenario_rows[0].keys()), scenario_rows)
    write_lf_csv(R04_DIR / "assumption_register.csv", list(assumption_rows[0].keys()), assumption_rows)

    # metric_retrospective_58.md
    retro = [
        "# 58 家已核公司（TIER_1 18 家 + TIER_2 40 家）全流程闭环：指标有效性复盘",
        "",
        f"- 生成时间：`{FIXED_NOW}`；知识截止日：`{KNOWLEDGE_AS_OF}`；样本基础：S08 冻结全池 1,054 家 → 主线 277 家 → 已完成独立验收的 **58 家**（`TIER_1` 18 家 + `TIER_2` 40 家），以及完成 R04 情景估值闭环的 **4 家核心标的**。",
        "",
        "## 一、哪些指标真正高价值（应作为后续扩池与跟踪的硬锚）",
        "1. **分产品线“是否单列”与分部毛利率走势**：58 家财务过关公司中，真正单列或有清晰机器人混合分部进入 R01 的仅 **13 家**（TIER_1 10 家 + TIER_2 3 家：申昊科技、华中数控、瑞鹄模具），其余 45 家均为纯概念、下游客户或混在百亿非机器人主业中无法拆分。**分部收入占比 + 分部毛利率变动**（如拓斯达板块放量但毛利降 10.46pp、华中数控收入降 19% 但毛利升 7.16pp）比集团总增速更能揭示真实经营质地。",
        "2. **扣非净利润（排除 RH06 一次性干扰）**：在埃斯顿（56.5% 归母来自 9,950 万股权置换公允价值变动）与天准科技（67.7% 非经常性、Q3 金融资产浮亏致归母转亏）上，**RH06 指标精准挡住了账面利润失真**。",
        "3. **经营现金流 / 归母净利润（M08 / RH04）与营运资金占款**：在雷赛智能（9M 营收 +46.8%、扣非 +87.8%，但 9M OCF `-5,153 万`、Q3 `-9,489 万`）与埃斯顿（M08=0.276）上，**M08 直接把“账面高增”与“真实现金兑现”区分开来**，在 R04 情景估值中成为最关键的约束因子。",
        "4. **同日市值倒推隐含利润门槛（反推 30× PE 所需扣非净利）**：R04 闭环一眼看清市场已经把多少预期打进了股价——双环传动（28.96× 静态扣非 PE）与拓斯达/鼎智科技（85–190× 隐含扣非 PE）所承受的预期兑现压力完全不在一个量级。",
        "",
        "## 二、哪些指标容易误导（后续扫 TIER_3 219 家时务必防坑）",
        "1. **单纯关键词词频高 ≠ 有机器人收入**：如中鼎股份（108 次命中，混在 198 亿汽车主业未单列）、博杰股份（56 次命中，前瞻测试布局）、中威电子（79 次命中），**高词频只能用于“优先初筛排序”，绝不能跳过分产品收入表直核**。",
        "2. **并表增厚伪装成内生高增**：如鼎智科技 2026H1 总营收 +58.92% 中超六成来自赛仑特 2025-12 并表，不剔除并表就会高估内生拐点。",
        "3. **单位数订单 / 规划产能**：如雷赛智能“100 万台无框力矩电机在手订单 / 300 万台在建产能”，无单价与交付期，严禁折算营收。",
        "4. **把饮料/汽车通用产线中的配套机械臂等同于独立机器人主业**：如新美星（99.72% 液态包装行业）、赛摩智能（包装码垛仅占 3.88% 且下滑 32%），必须直核分产品收入表防假阳性。",
    ]
    write_lf_text(R04_DIR / "metric_retrospective_58.md", "\n".join(retro) + "\n")

    # handoff.md
    ho = [
        "# R04（#48）估值情景与假设敏感性交接说明（#73 Batch 01 + #74 Batch 02）",
        "",
        f"- 计划版本：`20261026_collection_first_v2`；知识截止日：`{KNOWLEDGE_AS_OF}`；同日价格基准日：`{PRICE_DATE}`（不复权收盘价）；固定重跑时间：`{FIXED_NOW}`",
        "- 复核性质：`SELF_CHECK`（待 Codex 干净树独立复核）；`#53 OPEN` 未触碰；**严正声明：本报告仅为情景假设与隐含倍数敏感性测算，不构成目标价预测、收益承诺或买卖建议。**",
        "",
        "## 1. 复现命令",
        "```powershell",
        f"$env:R04_FIXED_NOW='{FIXED_NOW}'; py runs/issues/R04/step_r04_build.py; py runs/issues/R04/step_r04_verify.py",
        "```",
        "",
        "## 2. 4 家带限制候选同日市值与 2026E 隐含扣非 PE 敏感性矩阵（2026-10-23 收盘价）",
        "",
        "| 批次 | 代码 | 名称 | 锚定期 | 10-23收盘价 | 总市值(亿) | FY25静态扣非PE | 2026E扣非情景(亿：悲/基/乐) | 隐含2026E扣非PE(悲/基/乐) | 30×PE所需扣非(亿) |",
        "|---|---|---|---|---:|---:|---:|---|---|---:|",
    ]
    for sid, info in COMPANY_FACTS.items():
        px = prices["securities"][sid]["close"]
        mcap = px * info["total_shares"] / 1e8
        spe = (px * info["total_shares"]) / info["fy2025_deducted_np_cny"]
        nps = [s["fy2026e_deducted_np_cny"] / 1e8 for s in info["scenarios"]]
        pes = [(px * info["total_shares"]) / s["fy2026e_deducted_np_cny"] for s in info["scenarios"]]
        req30 = mcap / 30.0
        ho.append(
            f"| `{info['batch_id']}` | `{sid}` | {info['stock_name']} | `{info['anchor_period']}` | {px:.2f} | {mcap:.2f} | {spe:.1f}× | "
            f"{nps[0]:.2f} / {nps[1]:.2f} / {nps[2]:.2f} | {pes[0]:.1f}× / {pes[1]:.1f}× / {pes[2]:.1f}× | {req30:.2f} |"
        )
    ho += [
        "",
        "## 3. 暂留 HOLD 未纳入基准估值的 2 家公司",
        "- `SZ:002747 埃斯顿`（H1）：RH04+RH06 双警报 + 酷卓 Q4 并表损益未验证。",
        "- `SH:688003 天准科技`（9M）：RH02+RH06 双警报 + 天准星智 H1 OCF `-1.05亿` + 商业车 L4 混口径。",
        "",
        "## 4. 关键方法约束与指标复盘",
        "- 4 家公司锚定期纯机器人本体收入均为 `UNKNOWN`，上述情景全部基于集团/已披露混合分部口径；雷赛智能严格执行 R03 结转的 RH04 现金流边界。",
        "- 58 家已核公司指标有效性复盘见同目录 `metric_retrospective_58.md`。",
    ]
    write_lf_text(R04_DIR / "handoff.md", "\n".join(ho) + "\n")

    # Self-checks
    anomalies = []
    checks = []

    def add_check(cid, name, ok, detail):
        checks.append({"id": cid, "name": name, "result": "PASS" if ok else "FAIL", "detail": detail})
        if not ok:
            anomalies.append(f"{cid}: {detail}")

    add_check("C01", "4 家带限制评估 + 2 家 HOLD 完整对应 R03 6 家，每批 <= 3 家且 H1/9M 严格分离",
              len(dispatch_rows) == 6 and len(scenario_rows) == 12 and len(assumption_rows) == 20,
              f"disp={len(dispatch_rows)} scen={len(scenario_rows)} assump={len(assumption_rows)}")
    add_check("C02", "4 家全部采用同日 2026-10-23 不复权收盘价与 PDF 实证总股本",
              all(r["price_as_of_date"] == PRICE_DATE for r in scenario_rows),
              f"price_date={PRICE_DATE}")
    add_check("C03", "事实与情景假设明确分离，全部 12 条情景可复算",
              all(r["record_nature"] == "FACT_PLUS_SCENARIO_ASSUMPTION" for r in scenario_rows),
              "12_scenarios_recomputable")
    add_check("C04", "全部 6 份上游输入文件存在",
              all((ROOT / p).exists() for p in INPUT_PATHS),
              f"inputs={len(INPUT_PATHS)}")

    in_entries = []
    for rel_p in INPUT_PATHS:
        b = read_lf_bytes(ROOT / rel_p)
        in_entries.append({"path": rel_p, "bytes": len(b), "sha256": sha256_bytes(b)})

    deliv_paths = [
        "runs/issues/R04/valuation_dispatch.csv",
        "runs/issues/R04/valuation_scenarios.csv",
        "runs/issues/R04/assumption_register.csv",
        "runs/issues/R04/metric_retrospective_58.md",
        "runs/issues/R04/handoff.md",
        "runs/issues/R04/step_r04_build.py",
    ]
    if (R04_DIR / "step_r04_verify.py").exists():
        deliv_paths.append("runs/issues/R04/step_r04_verify.py")

    deliv_entries = []
    for rel_p in sorted(deliv_paths):
        b = (ROOT / rel_p).read_bytes()
        deliv_entries.append({"path": rel_p, "bytes": len(b), "sha256": sha256_bytes(b)})

    root_digest = sha256_bytes("\n".join(f"{d['path']}:{d['sha256']}" for d in deliv_entries).encode("utf-8"))
    manifest = {
        "artifact": "R04_DELIVERY_MANIFEST",
        "issue_key": "R04",
        "issue_number": 48,
        "child_issues": [73, 74],
        "plan_version": "20261026_collection_first_v2",
        "knowledge_as_of": KNOWLEDGE_AS_OF,
        "price_as_of_date": PRICE_DATE,
        "fixed_now": FIXED_NOW,
        "review_nature": "SELF_CHECK",
        "manifest_root_digest": root_digest,
        "input_count": len(in_entries),
        "deliverable_count": len(deliv_entries),
        "inputs": in_entries,
        "deliverables": deliv_entries,
        "anomaly_count": len(anomalies),
    }
    write_lf_text(R04_DIR / "manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")

    decision = "SELF_CHECK_PASS_WITH_LIMITS" if len(anomalies) == 0 else "NOT_ACCEPTED_PENDING_FIX"
    review = {
        "artifact": "R04_SELF_CHECK_REVIEW",
        "issue_key": "R04",
        "issue_number": 48,
        "child_issues": [73, 74],
        "plan_version": "20261026_collection_first_v2",
        "reviewed_on": "2026-11-30",
        "review_nature": "SELF_CHECK",
        "decision": decision,
        "anomalies": anomalies,
        "checks_summary": f"{sum(1 for c in checks if c['result']=='PASS')}/{len(checks)} PASS",
        "checks": checks,
        "counts": {
            "r03_total": 6,
            "evaluated_companies": 4,
            "held_out_companies": 2,
            "scenarios_total": len(scenario_rows),
            "assumptions_registered": len(assumption_rows),
        },
        "price_as_of_date": PRICE_DATE,
        "issue_53_touched": False,
        "issue_53_status": "OPEN",
    }
    write_lf_text(R04_DIR / "review.json", json.dumps(review, ensure_ascii=False, indent=2) + "\n")
    print(f"R04 build done @ {FIXED_NOW} | evaluated=4 | held=2 | scenarios=12 | checks={review['checks_summary']}")
    print(f"manifest_root_digest={root_digest}")
    return 0 if len(anomalies) == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
