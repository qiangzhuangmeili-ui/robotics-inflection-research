#!/usr/bin/env python3
"""Deterministic builder for R04 TIER_3 3-company extension (SZ:300503, SZ:301510, SZ:300748)."""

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
FIXED_NOW = os.environ.get("R04_T3_FIXED_NOW", "2026-12-02T14:00:00+08:00")
KNOWLEDGE_AS_OF = "2026-10-25"
PRICE_DATE = "2026-10-23"

INPUT_PATHS = [
    "runs/issues/R04/tier3_3co/release_r04_tier3_3co.json",
    "runs/issues/R04/tier3_3co/market_price_snapshot_20261023_t3.json",
    "runs/issues/R03/tier3_3co/acceptance_r03_t3_20261202.json",
    "runs/issues/R03/tier3_3co/inflection_cases.csv",
    "runs/issues/R01/tier3_3co/attribution_review.json",
]

COMPANY_FACTS = {
    "SZ:300503": {
        "stock_name": "昊志机电",
        "batch_id": "R04_T3_BATCH_01",
        "anchor_period": "20260630",
        "total_shares": 308226785,
        "shares_source": "DOC-526AAF546AFEBA1A (2026H1 p60 资产负债表期末总股本，统一采用2026-10-23收盘价×H1期末总股本口径；注：期后2026-08-26新增股份上市后总股本变更为310,688,746股，+0.80%)",
        "fy2025_rev_cny": 1594735228.37,
        "fy2025_np_cny": 119252946.59,
        "fy2025_deducted_np_cny": 89367686.87,
        "fy2025_source": "DOC-6D90B7996578185B (2025年报 p9)",
        "anchor_rev_cny": 1166348469.27,
        "anchor_np_cny": 232342843.01,
        "anchor_deducted_np_cny": 217030774.07,
        "anchor_ocf_cny": 51623946.38,
        "anchor_source": "DOC-526AAF546AFEBA1A (2026H1 p8)",
        "valuation_scope_basis": "RH04已触发(M08=0.222)下的集团总量口径（主轴类占H1营收69.96%，功能部件14.23%+运控13.24%均属混合分部，纯机器人收入UNKNOWN；严禁设纯机器人独立估值溢价或假设高现金转化率）",
        "scenarios": [
            {
                "scenario": "BEAR",
                "fy2026e_rev_cny": 2050000000.0,
                "fy2026e_deducted_np_cny": 320000000.0,
                "driver_note": "假设H2 PCB/3C主轴景气回落且毛利率自44%高位回吐，H2扣非由H1的2.17亿降至约1.03亿，全年营收20.5亿(+28.5%)、扣非3.20亿。",
                "cash_sensitivity": "RH04警报：H1 OCF仅5,162万(M08=0.222)，若H2回款不及预期致全年M08<0.5，自由现金流明显承压。",
            },
            {
                "scenario": "BASE",
                "fy2026e_rev_cny": 2350000000.0,
                "fy2026e_deducted_np_cny": 420000000.0,
                "driver_note": "假设H2大致延续H1节奏（H2扣非约2.03亿），全年营收23.5亿(+47.4%)、扣非4.20亿（扣非净利率约17.9%）；纯机器人增量不单独拆分。",
                "cash_sensitivity": "基准情景显式纳入高增长下的营运资金占款，假设全年M08仅逐步修复至0.4-0.6区间（严禁假设>=1.0）。",
            },
            {
                "scenario": "BULL",
                "fy2026e_rev_cny": 2600000000.0,
                "fy2026e_deducted_np_cny": 500000000.0,
                "driver_note": "假设H2主轴景气延续叠加功能部件高增与Infranor减亏，H2扣非升至约2.83亿，全年扣非5.00亿（隐含PE 38.4×）。",
                "cash_sensitivity": "乐观情景仍以全年M08>=0.5及2026年报单列机器人部件收入为前置验证条件；30×PE对应扣非门槛6.40亿。",
            },
        ],
    },
    "SZ:301510": {
        "stock_name": "固高科技",
        "batch_id": "R04_T3_BATCH_01",
        "anchor_period": "20260630",
        "total_shares": 400010000,
        "shares_source": "DOC-200BF750C8A6F81C (2026H1 p49 资产负债表期末总股本，统一采用2026-10-23收盘价×H1期末总股本口径；注：期后两次行权后2026-09-24总股本增至404,422,880股，+1.10%)",
        "fy2025_rev_cny": 549585556.38,
        "fy2025_np_cny": 62955193.39,
        "fy2025_deducted_np_cny": 55081099.81,
        "fy2025_source": "DOC-15E7B10078D8845B (2025年报 p7)",
        "anchor_rev_cny": 390734619.34,
        "anchor_np_cny": 83737585.69,
        "anchor_deducted_np_cny": 76514309.60,
        "anchor_ocf_cny": -824116.02,
        "anchor_source": "DOC-200BF750C8A6F81C (2026H1 p7)",
        "valuation_scope_basis": "RH04已触发(M08=-0.010、H1 OCF转负-82万)下的集团通用运控总量口径（核心部件82.01%+系统13.59%覆盖半导体/3C/数控/机器人，纯机器人下游UNKNOWN；严禁假设高现金转化率或给予纯机器人溢价）",
        "scenarios": [
            {
                "scenario": "BEAR",
                "fy2026e_rev_cny": 720000000.0,
                "fy2026e_deducted_np_cny": 120000000.0,
                "driver_note": "假设H2半导体/3C下游需求放缓、核心部件毛利率跌破50%且3.68亿应收账款引发坏账计提，H2扣非降至约0.43亿，全年扣非1.20亿。",
                "cash_sensitivity": "RH04核心警报：H1 OCF=-82.41万(M08=-0.010)，若H2回款不及预期致全年OCF持续偏弱，自由现金流估值不成立(NOT_APPLICABLE_NEGATIVE_OCF)。",
            },
            {
                "scenario": "BASE",
                "fy2026e_rev_cny": 820000000.0,
                "fy2026e_deducted_np_cny": 155000000.0,
                "driver_note": "假设H2略高于H1节奏（H2扣非约0.78亿），全年营收8.20亿(+49.2%)、扣非1.55亿（扣非净利率约18.9%），隐含PE仍达71.5×。",
                "cash_sensitivity": "基准情景强制扣减应收账款激增(+43.74%至3.68亿)对现金流的占压，假设全年M08仅缓慢修复至0.3-0.5区间（严禁假设>=1.0）。",
            },
            {
                "scenario": "BULL",
                "fy2026e_rev_cny": 920000000.0,
                "fy2026e_deducted_np_cny": 190000000.0,
                "driver_note": "假设运控核心部件维持高增且东莞固高减亏，H2扣非达约1.13亿，全年扣非1.90亿；仍不单独拆分纯机器人下游收入。",
                "cash_sensitivity": "即使乐观情景隐含扣非PE仍达58.3×（30×PE对应扣非3.69亿），须以全年M08>=0.5及毛利率企稳为前提。",
            },
        ],
    },
    "SZ:300748": {
        "stock_name": "金力永磁",
        "batch_id": "R04_T3_BATCH_01",
        "anchor_period": "20260630",
        "total_shares": 1375589297,
        "shares_source": "DOC-D8C9FB4810FF707C (2026H1 p37/p45 资产负债表期末总股本，含A股1,140,825,581股[82.93%]+H股234,763,716股[17.07%]，统一采用2026-10-23 A股收盘价×H1期末总股本口径；注：期后2026-08-07 H股配发及回购注销后总股本为1,381,970,097股[+0.46%]，2026-10-23翌日披露报表注销813,600股H股后为1,381,156,497股[+0.40%])",
        "fy2025_rev_cny": 7717521714.96,
        "fy2025_np_cny": 705606447.34,
        "fy2025_deducted_np_cny": 619729594.23,
        "fy2025_source": "DOC-E7BA08ABDEDD1D87 (2025年报 p8)",
        "anchor_rev_cny": 4649284465.03,
        "anchor_np_cny": 462235981.25,
        "anchor_deducted_np_cny": 398537018.95,
        "anchor_ocf_cny": 1205874754.47,
        "anchor_source": "DOC-D8C9FB4810FF707C (2026H1 p8)",
        "valuation_scope_basis": "集团稀土永磁总量口径（机器人及工业伺服电机仅占H1营收5.61%且口径混合，新能源车/变频空调/风电合计占73.87%，纯具身转子收入UNKNOWN，保留上游RH02待判状态；严禁单设具身营收基数或高倍数溢价；总市值按R04统一A股口径=A股收盘价×H1期末总股本，显式披露A+H折价及2026-08期后股本+0.46%变动）",
        "scenarios": [
            {
                "scenario": "BEAR",
                "fy2026e_rev_cny": 8800000000.0,
                "fy2026e_deducted_np_cny": 680000000.0,
                "driver_note": "假设H2稀土价格回落或新能源车磁材竞争加剧致集团毛利率回吐超3pp，H2扣非由H1的3.99亿回落至约2.81亿，全年扣非6.80亿。",
                "cash_sensitivity": "集团H1造血强劲(OCF 12.06亿、M08=2.609)，但稀土价格与存货波动(保留上游RH02待判)仍显著影响营运资金。",
            },
            {
                "scenario": "BASE",
                "fy2026e_rev_cny": 9600000000.0,
                "fy2026e_deducted_np_cny": 820000000.0,
                "driver_note": "假设H2略高于H1节奏（H2扣非约4.21亿），全年营收96.0亿(+24.4%)、扣非8.20亿(+32.3%)；机器人及工业伺服混合占比维持约5%-6%，不单列纯具身收入。",
                "cash_sensitivity": "按A股收盘价×H1期末总股本口径基准隐含PE 43.1×（注：H1期末H股股本权重17.07%，按2026-10-23 H股收盘14.43港元及当日中间价0.85696元/港元折算，H股较A股折价51.83%，按H1股数分市场计价合计市值较全股本按A股计价低8.85%）；现金流安全垫优于RH04触发标的。",
            },
            {
                "scenario": "BULL",
                "fy2026e_rev_cny": 10500000000.0,
                "fy2026e_deducted_np_cny": 980000000.0,
                "driver_note": "假设新能源车/空调磁材需求景气、包头三期产能顺利爬坡叠加伺服/机器人混合板块维持高增，H2扣非达约5.81亿，全年扣非9.80亿。",
                "cash_sensitivity": "乐观情景隐含PE 36.0×（30×PE对应扣非11.77亿）；估值锚仍由稀土永磁主业主导，纯具身转子放量节奏待后续财报验证。",
            },
        ],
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
    prices = json.loads((OUT_DIR / "market_price_snapshot_20261023_t3.json").read_text(encoding="utf-8"))
    with (ROOT / "runs/issues/R03/tier3_3co/inflection_cases.csv").open("r", encoding="utf-8-sig") as f:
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
            "parent_issue_number": "48",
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
                "parent_issue_number": "48",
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

        for pname, f_or_a, bv, basev, bullv, unit, src, chk, imp in [
            ("same_day_close_price", "FACT", f"{px:.2f}", f"{px:.2f}", f"{px:.2f}", "CNY/share",
             f"Tencent fqkline unadjusted close on {PRICE_DATE}", "SAME_DAY_ALL_3_MATCH_TIER1", "计算总市值基准"),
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
             "结合R03反证与毛利/费用/现金流约束设定三档情景，严禁按规划产能或未披露订单折算",
             r03["r04_scenario_constraints"][:80], "决定2026E隐含扣非PE敏感性区间"),
        ]:
            aid += 1
            assumption_rows.append({
                "assumption_id": f"T3A{aid:02d}",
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

    write_lf_csv(OUT_DIR / "valuation_dispatch.csv", list(dispatch_rows[0].keys()), dispatch_rows)
    write_lf_csv(OUT_DIR / "valuation_scenarios.csv", list(scenario_rows[0].keys()), scenario_rows)
    write_lf_csv(OUT_DIR / "assumption_register.csv", list(assumption_rows[0].keys()), assumption_rows)

    ho = [
        "# R04（#48）TIER_3 新晋 3 家情景估值与假设敏感性交接说明",
        "",
        f"- 知识截止日：`{KNOWLEDGE_AS_OF}`；同日价格基准日：`{PRICE_DATE}`（不复权收盘价，与首批 4 家 TIER_1 核心标的完全同日对齐）；固定重跑时间：`{FIXED_NOW}`",
        "- 复核性质：`SELF_CHECK`（待 Codex 干净树独立复核）；`#53 OPEN` 未触碰；**严正声明：本报告仅为情景假设与隐含倍数敏感性测算，不构成目标价预测、收益承诺或买卖建议。**",
        "",
        "## 1. 复现命令",
        "```powershell",
        f"$env:R04_T3_FIXED_NOW='{FIXED_NOW}'; py runs/issues/R04/tier3_3co/step_r04_t3_build.py; py runs/issues/R04/tier3_3co/step_r04_t3_verify.py",
        "```",
        "",
        "## 2. TIER_3 新晋 3 家同日市值（10-23 收盘价 × H1 期末总股本）与 2026E 隐含扣非 PE 敏感性矩阵",
        "",
        "| 代码 | 名称 | 锚定期 | 10-23收盘价 | 按H1股本测算市值(亿) | FY25静态扣非PE | 2026E扣非情景(亿：悲/基/乐) | 隐含2026E扣非PE(悲/基/乐) | 30×PE所需扣非(亿) | 核心约束 |",
        "|---|---|---|---:|---:|---:|---|---|---:|---|",
    ]
    notes_short = {
        "SZ:300503": "RH04(M08=0.222)；主轴占70%",
        "SZ:301510": "RH04(M08=-0.010、OCF负)；通用运控混口径",
        "SZ:300748": "0 RH触发(RH02待判)；混合占比5.61%；A+H折价注记",
    }
    for sid, info in COMPANY_FACTS.items():
        px = prices["securities"][sid]["close"]
        mcap = px * info["total_shares"] / 1e8
        spe = (px * info["total_shares"]) / info["fy2025_deducted_np_cny"]
        nps = [s["fy2026e_deducted_np_cny"] / 1e8 for s in info["scenarios"]]
        pes = [(px * info["total_shares"]) / s["fy2026e_deducted_np_cny"] for s in info["scenarios"]]
        req30 = mcap / 30.0
        ho.append(
            f"| `{sid}` | {info['stock_name']} | `{info['anchor_period']}` | {px:.2f} | {mcap:.2f} | {spe:.1f}× | "
            f"{nps[0]:.2f} / {nps[1]:.2f} / {nps[2]:.2f} | {pes[0]:.1f}× / {pes[1]:.1f}× / {pes[2]:.1f}× | {req30:.2f} | {notes_short[sid]} |"
        )
    ho += [
        "",
        "## 3. 关键口径与风险边界",
        "- 3 家公司锚定期纯机器人收入均为 `UNKNOWN`，全部情景按集团总量/已披露混合分部口径建表。",
        "- **昊志机电**与**固高科技**均已触发 `RH04`（现金流显著落后于净利润），严禁假设 `OCF/净利 >= 1.0`。",
        "- **股本日期与期后变动注记**：为与 TIER_1 H1 锚定公司保持统一口径，本表市值统一采用 **`2026-10-23` 不复权收盘价 × `2026-06-30` H1 期末总股本**。截至知识截止日 `2026-10-25` 已披露的期后股本变动如下：① **昊志机电** 2026-08-26 新增股份上市后总股本增至 `310,688,746` 股（较 H1 `+0.80%`）；② **固高科技** 两次行权后 2026-09-24 总股本增至 `404,422,880` 股（较 H1 `+1.10%`）；③ **金力永磁** 2026-08-07 H 股配发及回购注销后为 `1,381,970,097` 股（`+0.46%`），2026-10-23 翌日披露报表注销 `813,600` 股 H 股后为 `1,381,156,497` 股（`+0.40%`）。",
        "- **金力永磁 A+H 折价注记**：`2026-06-30` 总股本 `1,375,589,297` 股中 H 股占比 `17.07%`（`234,763,716` 股）。按 `2026-10-23` H 股收盘 `14.43` 港元及当日汇率中间价 `0.85696` 元/港元折算，H 股每股较 A 股（`25.67` 元）折价 `51.83%`，按 H1 股数分市场计价的合计市值较全股本按 A 股计价低 `8.85%`。",
    ]
    write_lf_text(OUT_DIR / "handoff.md", "\n".join(ho) + "\n")

    in_entries = []
    for rel_p in INPUT_PATHS:
        b = read_lf_bytes(ROOT / rel_p)
        in_entries.append({"path": rel_p, "bytes": len(b), "sha256": sha256_bytes(b)})

    deliv_paths = [
        "runs/issues/R04/tier3_3co/valuation_dispatch.csv",
        "runs/issues/R04/tier3_3co/valuation_scenarios.csv",
        "runs/issues/R04/tier3_3co/assumption_register.csv",
        "runs/issues/R04/tier3_3co/handoff.md",
        "runs/issues/R04/tier3_3co/step_r04_t3_build.py",
        "runs/issues/R04/tier3_3co/step_r04_t3_verify.py",
    ]
    deliv_entries = []
    for rel_p in sorted(deliv_paths):
        b = (ROOT / rel_p).read_bytes()
        deliv_entries.append({"path": rel_p, "bytes": len(b), "sha256": sha256_bytes(b)})

    root_digest = sha256_bytes("\n".join(f"{d['path']}:{d['sha256']}" for d in deliv_entries).encode("utf-8"))
    manifest = {
        "artifact": "R04_T3_DELIVERY_MANIFEST",
        "issue_key": "R04_TIER3_3CO",
        "parent_issue_number": 48,
        "knowledge_as_of": KNOWLEDGE_AS_OF,
        "price_as_of_date": PRICE_DATE,
        "fixed_now": FIXED_NOW,
        "review_nature": "SELF_CHECK",
        "manifest_root_digest": root_digest,
        "input_count": len(in_entries),
        "deliverable_count": len(deliv_entries),
        "inputs": in_entries,
        "deliverables": deliv_entries,
    }
    write_lf_text(OUT_DIR / "manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")

    review = {
        "artifact": "R04_T3_SELF_CHECK_REVIEW",
        "issue_key": "R04_TIER3_3CO",
        "parent_issue_number": 48,
        "generated_at": FIXED_NOW,
        "knowledge_as_of": KNOWLEDGE_AS_OF,
        "price_as_of_date": PRICE_DATE,
        "review_nature": "SELF_CHECK",
        "decision": "SELF_CHECK_PASS_WITH_LIMITS",
        "companies_count": 3,
        "scenarios_count": len(scenario_rows),
        "assumptions_count": len(assumption_rows),
        "issue_53_touched": False,
        "issue_53_status": "OPEN",
        "manifest_root_digest": root_digest,
    }
    write_lf_text(OUT_DIR / "review.json", json.dumps(review, ensure_ascii=False, indent=2) + "\n")
    print(f"R04_TIER3_3CO built: 3 companies, 9 scenarios | root={root_digest[:12]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
