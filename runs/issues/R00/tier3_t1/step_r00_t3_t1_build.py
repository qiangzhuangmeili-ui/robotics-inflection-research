#!/usr/bin/env python3
"""Deterministic builder for R00 TIER_3 T1 (T1a 5 + T1b 5 = 10 companies, local direct PDF audit)."""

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
FIXED_NOW = os.environ.get("R00_T3_T1_FIXED_NOW", "2026-12-02T13:05:00+08:00")
KNOWLEDGE_AS_OF = "2026-10-25"

INPUT_PATHS = [
    "runs/issues/R00/tier3_t1/release_r00_tier3_t1.json",
    "runs/issues/S08/acceptance_s08_20261126.json",
    "runs/issues/S08/business_verification_candidates.csv",
    "runs/issues/S05/quality_flags.csv",
    "runs/collection/collection_index.csv",
]

# Audited register & verbatim 1-based physical-page quotes from on-disk official PDFs
COMPANIES = [
    {
        "batch_id": "R00_T3_BATCH_01",
        "prescan_group": "T1a_REV_DIRECT_ROBOT",
        "security_id": "SZ:300823",
        "stock_name": "建科智能",
        "anchor_period": "20260630",
        "robot_exposure_verdict": "SPECIALIZED_NON_GENERAL_ROBOT",
        "commercial_stage_verdict": "MASS_PRODUCTION_REVENUE",
        "robot_revenue_separately_disclosed": "YES_SPECIALIZED_REBAR_MACHINE",
        "fy2025_robot_related_line": "智能单件钢筋成型机器人216,638,179.15元(52.96%,-6.43%)+智能组合钢筋成型机器人111,528,120.93元(27.27%,-20.63%)，年报p38",
        "anchor_robot_related_line": "2026H1智能单件钢筋成型机器人122,006,732.12元(+36.76%,毛利率49.20%)+智能组合钢筋成型机器人43,649,420.62元(-1.37%,毛利率41.98%)，半年报p28",
        "s05_risk_summary": "触发RH02(M11存货天数+85.31天)，其余4项NOT_TRIGGERED；2026H1资产减值-609.74万(存货跌价准备)",
        "routing_recommendation": "OBSERVE_HOLD",
        "one_sentence_summary": "主业为智能化钢筋加工装备（建筑/基建钢筋弯曲成型专用机），虽产品命名为“钢筋成型机器人”且H1业绩回暖，但非通用工业/协作/人形机器人主线，叠加RH02存货天数上升，归入OBSERVE_HOLD。",
        "quotes": [
            ("annual_2025", 38, "FY25_REV_PRODUCT", "216,638,179.15"),
            ("h1_2026", 28, "H1_REV_PRODUCT", "122,006,732.12"),
        ],
    },
    {
        "batch_id": "R00_T3_BATCH_01",
        "prescan_group": "T1a_REV_DIRECT_ROBOT",
        "security_id": "SH:688475",
        "stock_name": "萤石网络",
        "anchor_period": "20260930",
        "robot_exposure_verdict": "DIRECT_DISCLOSED_TINY_DECLINING",
        "commercial_stage_verdict": "MASS_PRODUCTION_REVENUE",
        "robot_revenue_separately_disclosed": "YES",
        "fy2025_robot_related_line": "智能服务机器人113,705,479.62元(占1.93%,-31.48%,毛利率8.65%/-5.93pp)，年报p35",
        "anchor_robot_related_line": "9M三季报未拆产品；9M总营收46.51亿(+8.34%)、扣非6.05亿(+54.73%)但OCF转负至-1.35亿，三季报p1",
        "s05_risk_summary": "触发RH04(M08=-0.220，9M OCF -1.35亿)、RH02待核；9M三季报未拆分产品利润贡献",
        "routing_recommendation": "OBSERVE_DEFER",
        "one_sentence_summary": "智能服务机器人虽独立单列，但FY25仅占营收1.93%、同比大降31.48%且毛利率跌至8.65%；9M三季报未拆分产品收入/利润且触发RH04现金流转负(-1.35亿)，归入OBSERVE_DEFER。",
        "quotes": [
            ("annual_2025", 35, "FY25_REV_PRODUCT", "113,705,479.62"),
            ("q3_2026", 1, "9M_MAJOR_FIN", "4,650,855,146.41"),
        ],
    },
    {
        "batch_id": "R00_T3_BATCH_01",
        "prescan_group": "T1a_REV_DIRECT_ROBOT",
        "security_id": "SZ:002380",
        "stock_name": "科远智慧",
        "anchor_period": "20260630",
        "robot_exposure_verdict": "DIRECT_DISCLOSED_MINOR_SHARE",
        "commercial_stage_verdict": "MASS_PRODUCTION_REVENUE",
        "robot_revenue_separately_disclosed": "YES",
        "fy2025_robot_related_line": "工业机器人57,189,781.49元(占FY25营收3.06%)，年报p13",
        "anchor_robot_related_line": "2026H1工业机器人34,482,766.57元(占3.18%,同比+3.10%)，半年报p12",
        "s05_risk_summary": "触发RH04(M08=-0.023，H1 OCF -371.51万)；主业为工业自动化(78.92%)及工业AI(16.88%)",
        "routing_recommendation": "OBSERVE_HOLD",
        "one_sentence_summary": "独立单列工业机器人但H1仅3,448万（占3.18%、同比+3.10%），对集团工业自动化/工业AI主业拉动微弱且触发RH04，归入OBSERVE_HOLD。",
        "quotes": [
            ("annual_2025", 13, "FY25_REV_PRODUCT", "57,189,781.49"),
            ("h1_2026", 12, "H1_REV_PRODUCT", "34,482,766.57"),
        ],
    },
    {
        "batch_id": "R00_T3_BATCH_01",
        "prescan_group": "T1a_REV_DIRECT_ROBOT",
        "security_id": "SZ:002337",
        "stock_name": "赛象科技",
        "anchor_period": "20260630",
        "robot_exposure_verdict": "DIRECT_DISCLOSED_TINY_DECLINING",
        "commercial_stage_verdict": "MASS_PRODUCTION_REVENUE",
        "robot_revenue_separately_disclosed": "YES",
        "fy2025_robot_related_line": "机器人及相关设备制造40,471,645.51元(占5.85%,-28.40%)，年报p13",
        "anchor_robot_related_line": "2026H1机器人及相关设备制造1,856,453.84元(占0.48%,-64.30%,毛利率28.02%)，半年报p11-12",
        "s05_risk_summary": "触发RH05(M04毛利率-2.03pp)；2026H1扣非1,840.89万(-49.85%)；主业为轮胎专用/通用机械设备(占93.9%)",
        "routing_recommendation": "OBSERVE_DEFER",
        "one_sentence_summary": "机器人及相关设备制造收入连续下滑，2026H1断崖萎缩64.30%至仅185.65万（占0.48%），叠加主业扣非近腰斩与RH05毛利预警，归入OBSERVE_DEFER。",
        "quotes": [
            ("annual_2025", 13, "FY25_REV_PRODUCT", "40,471,645.51"),
            ("h1_2026", 11, "H1_REV_PRODUCT", "1,856,453.84"),
        ],
    },
    {
        "batch_id": "R00_T3_BATCH_01",
        "prescan_group": "T1a_REV_DIRECT_ROBOT",
        "security_id": "SZ:301005",
        "stock_name": "超捷股份",
        "anchor_period": "20260630",
        "robot_exposure_verdict": "DIRECT_DISCLOSED_MINOR_SHARE",
        "commercial_stage_verdict": "SMALL_BATCH_REVENUE",
        "robot_revenue_separately_disclosed": "YES_FY25_ONLY",
        "fy2025_robot_related_line": "机器人零部件1,729,380.53元(占0.20%,上年为0；人形机器人螺钉/锁紧螺母小批量正式订单)，年报p23",
        "anchor_robot_related_line": "2026H1占比不足10%未单列(纯机器人金额UNKNOWN)；H1总营收4.19亿(+7.26%)、扣非886.51万(-58.28%)，半年报p7/p11",
        "s05_risk_summary": "0项RH触发，仅RH02待核(M08=2.045现金流稳健)；主业为汽车紧固件(占80%+)及航空航天零部件(7.6%)",
        "routing_recommendation": "OBSERVE_HOLD",
        "one_sentence_summary": "FY25单列机器人零部件172.94万（人形螺钉/紧固件小批量订单），但占比仅0.20%体量极小，且H1扣非下降58.28%，暂留OBSERVE_HOLD待放量。",
        "quotes": [
            ("annual_2025", 23, "FY25_REV_PRODUCT", "1,729,380.53"),
            ("h1_2026", 11, "H1_ROBOT_PRODUCT", "应用于人形机器人关节、电机、身"),
        ],
    },
    {
        "batch_id": "R00_T3_BATCH_02",
        "prescan_group": "T1b_REV_CORE_COMP",
        "security_id": "SZ:300503",
        "stock_name": "昊志机电",
        "anchor_period": "20260630",
        "robot_exposure_verdict": "CORE_COMPONENT_MIXED_SEGMENT",
        "commercial_stage_verdict": "MASS_PRODUCTION_REVENUE",
        "robot_revenue_separately_disclosed": "MIXED_SEGMENT",
        "fy2025_robot_related_line": "转台/直线电机/减速器等功能部件219,880,196.28元(13.79%,+19.91%)+运动控制产品285,257,002.29元(17.89%,-9.11%)，年报p34；谐波减速器/无框电机批量应用于协作机器人并适配头部人形原型测试",
        "anchor_robot_related_line": "2026H1功能部件165,985,115.05元(+78.25%,毛利率38.93%/+3.56pp)+运动控制154,377,768.79元(+15.00%,毛利率42.25%/+0.83pp)，合计占27.47%；总营收11.66亿(+65.86%)、扣非2.17亿(+390.85%)，半年报p8/p27",
        "s05_risk_summary": "触发RH04(M08=0.222，H1 OCF 5,162万远低于归母2.32亿)、RH02待核；主轴类占70%为最大业绩引擎",
        "routing_recommendation": "ADVANCE_TO_R01",
        "one_sentence_summary": "具备谐波减速器/关节模组/无框力矩电机/运控全套核心部件布局，2026H1功能部件+78.25%、扣非暴增390.85%，建议带RH04现金流警报与主轴/机器人混合口径限制进R01深核归因。",
        "quotes": [
            ("annual_2025", 34, "FY25_REV_PRODUCT", "219,880,196.28"),
            ("h1_2026", 27, "H1_REV_PRODUCT", "165,985,115.05"),
        ],
    },
    {
        "batch_id": "R00_T3_BATCH_02",
        "prescan_group": "T1b_REV_CORE_COMP",
        "security_id": "SZ:301510",
        "stock_name": "固高科技",
        "anchor_period": "20260630",
        "robot_exposure_verdict": "CORE_COMPONENT_MIXED_SEGMENT",
        "commercial_stage_verdict": "MASS_PRODUCTION_REVENUE",
        "robot_revenue_separately_disclosed": "MIXED_SEGMENT",
        "fy2025_robot_related_line": "运动控制核心部件类380,722,150.16元(69.27%,+29.44%)+运动控制系统类92,445,534.41元(16.82%,+31.05%)+整机63,828,846.09元(11.61%,+53.49%)，年报p13",
        "anchor_robot_related_line": "2026H1运动控制核心部件320,427,130.85元(占82.01%,+85.92%,毛利率52.90%)+运动控制系统53,110,856.40元(占13.59%,+18.87%,毛利率47.05%)；总营收3.91亿(+59.77%)、扣非7,651万(+173.88%)，半年报p7/p12-13",
        "s05_risk_summary": "触发RH04(M08=-0.010，H1 OCF -82.41万 vs 归母8,374万，应收账款升至3.68亿)，其余4项NOT_TRIGGERED",
        "routing_recommendation": "ADVANCE_TO_R01",
        "one_sentence_summary": "国内运动控制平台核心标的（运控部件+系统占营收95.6%），2026H1运控核心部件同比+85.92%、扣非+173.88%，建议带RH04现金流警报与通用工控/机器人下游混合口径限制进R01深核。",
        "quotes": [
            ("annual_2025", 13, "FY25_REV_PRODUCT", "380,722,150.16"),
            ("h1_2026", 12, "H1_MAJOR_FIN", "390,734,619.34"),
        ],
    },
    {
        "batch_id": "R00_T3_BATCH_02",
        "prescan_group": "T1b_REV_CORE_COMP",
        "security_id": "SZ:300802",
        "stock_name": "矩子科技",
        "anchor_period": "20260630",
        "robot_exposure_verdict": "INDIRECT_INDUSTRIAL_VISION",
        "commercial_stage_verdict": "MASS_PRODUCTION_REVENUE",
        "robot_revenue_separately_disclosed": "NO",
        "fy2025_robot_related_line": "机器视觉设备359,038,931.31元(46.41%,+39.53%，主攻PCB/SMT/半导体3D AOI检测，无机器人单列收入)，年报p18",
        "anchor_robot_related_line": "2026H1机器视觉设备198,220,165.16元(占41.70%,+8.94%,毛利率45.07%)，增量主来自控制单元及设备(+150.32%)，半年报p15",
        "s05_risk_summary": "触发RH04(M08=0.312，H1 OCF 1,941万)、RH02待核；全文严格机器人词频仅11次",
        "routing_recommendation": "OBSERVE_HOLD",
        "one_sentence_summary": "机器视觉设备主攻PCB/SMT与半导体产线检测而非机器人本体/具身视觉，无机器人单列收入，H1视觉增速回落至8.94%且触发RH04，归入OBSERVE_HOLD。",
        "quotes": [
            ("annual_2025", 18, "FY25_REV_PRODUCT", "359,038,931.31"),
            ("h1_2026", 15, "H1_REV_PRODUCT", "198,220,165."),
        ],
    },
    {
        "batch_id": "R00_T3_BATCH_02",
        "prescan_group": "T1b_REV_CORE_COMP",
        "security_id": "SZ:300353",
        "stock_name": "东土科技",
        "anchor_period": "20260630",
        "robot_exposure_verdict": "DIRECT_COMMERCIAL_SMALL_BATCH_UNQUANTIFIED",
        "commercial_stage_verdict": "SMALL_BATCH_DELIVERY_UNQUANTIFIED_REV",
        "robot_revenue_separately_disclosed": "NO",
        "fy2025_robot_related_line": "智能控制器145,151,625.42元(14.81%,+117.63%)，无机器人单列收入(纯机器人收入UNKNOWN)，年报p33",
        "anchor_robot_related_line": "2026H1智能控制器41,020,738.72元(+49.09%,毛利率-7.61pp至32.35%，增长主因半导体设备控制与AI交通服务器，p24)；但半年报p20明确披露智能机器人通用电子架构已完成商业化交付验证，取得千万级订单并实现小批量供货(已确认收入金额UNKNOWN)",
        "s05_risk_summary": "触发RH01+RH06双警报；2026H1总营收-20.78%、扣非巨亏-1.47亿(-44.84%)、OCF -1.08亿",
        "routing_recommendation": "OBSERVE_HOLD",
        "one_sentence_summary": "半年报p20披露智能机器人通用电子架构已获千万级订单并小批量供货（非纯概念），但已确认机器人收入金额UNKNOWN，且H1总营收-20.78%、扣非巨亏1.47亿、触发RH01+RH06，故由DEFER调为OBSERVE_HOLD暂不进R01。",
        "quotes": [
            ("annual_2025", 33, "FY25_REV_PRODUCT", "145,151,625.42"),
            ("h1_2026", 20, "H1_ROBOT_COMMERCIAL", "面向国内智能机器人产业链的核心企业取得千万级订单，并已实现小批量供货"),
            ("h1_2026", 24, "H1_REV_PRODUCT", "半导体高端设备控制系统持续批量供货"),
        ],
    },
    {
        "batch_id": "R00_T3_BATCH_02",
        "prescan_group": "T1b_REV_CORE_COMP",
        "security_id": "SZ:301598",
        "stock_name": "博科测试",
        "anchor_period": "20260630",
        "robot_exposure_verdict": "ROBOT_TESTING_EQUIP_REV_UNVERIFIED",
        "commercial_stage_verdict": "PRODUCT_DEVELOPED_REV_UNVERIFIED",
        "robot_revenue_separately_disclosed": "NO",
        "fy2025_robot_related_line": "伺服液压测试系统解决方案198,070,464.37元(35.20%)+汽车测试试验系统354,576,832.55元(63.02%)，无机器人单列收入，年报p19",
        "anchor_robot_related_line": "2026H1伺服液压测试系统122,778,378.48元(+145.45%,毛利率54.74%,p25)；半年报p17-18已披露开发出关节模组测试台架/灵巧手与整机性能测试线等具身机器人检测设备，但销售收入未披露(UNKNOWN)",
        "s05_risk_summary": "触发RH04(M08=-0.315，H1 OCF -1,910.76万)",
        "routing_recommendation": "OBSERVE_DEFER",
        "one_sentence_summary": "主业为汽车测试与伺服液压测试系统，虽半年报p17-18已开发出关节模组/灵巧手/整机等具身机器人检测设备，但尚无已核实销售收入(UNKNOWN)且触发RH04，维持OBSERVE_DEFER。",
        "quotes": [
            ("annual_2025", 19, "FY25_REV_PRODUCT", "198,070,464.37"),
            ("h1_2026", 17, "H1_ROBOT_PRODUCT", "机器人检测设备包括关节模组测试台架，机器人零部件测试台以及整机功能测试线"),
            ("h1_2026", 25, "H1_REV_PRODUCT", "122,778,378.48"),
        ],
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

    # Load collection_index to bind exact document_id and local_file for every quote
    doc_map: dict[tuple[str, str], dict] = {}
    with (ROOT / "runs/collection/collection_index.csv").open("r", encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            doc_map[(r["security_id"], r["slot_id"])] = r

    dispatch_rows = []
    register_rows = []
    quote_rows = []

    for c in COMPANIES:
        sid = c["security_id"]
        dispatch_rows.append({
            "batch_id": c["batch_id"],
            "prescan_group": c["prescan_group"],
            "parent_issue": "44",
            "security_id": sid,
            "stock_name": c["stock_name"],
            "anchor_period": c["anchor_period"],
            "routing_recommendation": c["routing_recommendation"],
            "knowledge_as_of": KNOWLEDGE_AS_OF,
        })
        register_rows.append({
            "security_id": sid,
            "stock_name": c["stock_name"],
            "batch_id": c["batch_id"],
            "prescan_group": c["prescan_group"],
            "anchor_period": c["anchor_period"],
            "knowledge_as_of": KNOWLEDGE_AS_OF,
            "robot_exposure_verdict": c["robot_exposure_verdict"],
            "commercial_stage_verdict": c["commercial_stage_verdict"],
            "robot_revenue_separately_disclosed": c["robot_revenue_separately_disclosed"],
            "fy2025_robot_related_line": c["fy2025_robot_related_line"],
            "anchor_robot_related_line": c["anchor_robot_related_line"],
            "s05_risk_summary": c["s05_risk_summary"],
            "evidence_quote_count": str(len(c["quotes"])),
            "routing_recommendation": c["routing_recommendation"],
            "one_sentence_summary": c["one_sentence_summary"],
            "source_executor": "Antigravity local PyMuPDF direct audit",
            "review_nature": "SELF_CHECK",
        })
        for q_idx, (sl, pno, topic, verbatim) in enumerate(c["quotes"], 1):
            dinfo = doc_map[(sid, sl)]
            quote_rows.append({
                "quote_id": f"{sid.replace(':', '_')}_{q_idx:02d}",
                "security_id": sid,
                "stock_name": c["stock_name"],
                "slot_id": sl,
                "document_id": dinfo["document_id"],
                "local_file": dinfo["local_file"],
                "physical_page": str(pno),
                "topic": topic,
                "verbatim_excerpt": verbatim,
            })

    write_lf_csv(OUT_DIR / "tier3_t1_batch_dispatch.csv", list(dispatch_rows[0].keys()), dispatch_rows)
    write_lf_csv(OUT_DIR / "tier3_t1_register.csv", list(register_rows[0].keys()), register_rows)
    write_lf_csv(OUT_DIR / "tier3_t1_evidence_quotes.csv", list(quote_rows[0].keys()), quote_rows)

    adv = [c for c in COMPANIES if c["routing_recommendation"] == "ADVANCE_TO_R01"]
    hold = [c for c in COMPANIES if c["routing_recommendation"] == "OBSERVE_HOLD"]
    defer = [c for c in COMPANIES if c["routing_recommendation"] == "OBSERVE_DEFER"]

    handoff_md = f"""# R00 业务核验交接（TIER_3 第一批 T1a+T1b 共 10 家本机直核）

- **生成时间**：`{FIXED_NOW}` ｜ **知识截止日**：`{KNOWLEDGE_AS_OF}` ｜ **外部积分消耗**：`0`（纯本机 PyMuPDF 官方 PDF 直核）
- **范围**：由 `TIER_3`（219 家）零积分双维初扫筛出的 `T1a`（5 家分产品表直接含“机器人”）+ `T1b`（5 家分产品表含运控/减速器/视觉/控制器），合计 **10 家**（9 家 H1 锚定 + 1 家 9M 锚定）。
- **分流结果**：**{len(adv)} 家晋级 `ADVANCE_TO_R01`**（昊志机电、固高科技），**{len(hold)} 家 `OBSERVE_HOLD`**（建科智能、科远智慧、超捷股份、矩子科技、东土科技），**{len(defer)} 家 `OBSERVE_DEFER`**（萤石网络、赛象科技、博科测试）。

## 一、晋级 `ADVANCE_TO_R01` 的 2 家核心标的（均带 `RH04` 现金流警报进入 R01）

1. **昊志机电 (`SZ:300503`, H1)**：2026H1 总营收 `11.66 亿`（`+65.86%`）、扣非 **`2.17 亿`（`+390.85%`）**；`转台/直线电机/减速器等功能部件` `1.66 亿`（`+78.25%`，毛利率 `38.93%`）+ `运动控制产品` `1.54 亿`（`+15.00%`，毛利率 `42.25%`）合计占 `27.47%`；谐波减速器/无框电机已批量用于协作机器人并适配头部人形原型测试。**R01 重点核查**：`RH04`（`M08=0.222`，OCF `5,162 万` 远低于归母 `2.32 亿`）成因，以及主轴类（占 70%）vs 机器人部件的真实盈利贡献。
2. **固高科技 (`SZ:301510`, H1)**：2026H1 总营收 `3.91 亿`（`+59.77%`）、扣非 **`7,651 万`（`+173.88%`）**；`运动控制核心部件类` `3.20 亿`（占 `82.01%`，`+85.92%`，毛利率 `52.90%`）+ `运动控制系统类` `5,311 万`（`+18.87%`）合计占 `95.60%`。**R01 重点核查**：`RH04`（`M08=-0.010`，H1 OCF `-82.41 万`、应收账款增至 `3.68 亿`）成因，以及通用工控与机器人下游的边界。

## 二、其余 8 家排雷与观察结论

- **`OBSERVE_HOLD`（5 家）**：建科智能（建筑钢筋成型专用机，非工业/人形机器人，且触发 `RH02`）、科远智慧（工业机器人 H1 仅 `3,448 万` 占 `3.18%`，`+3.10%`，触发 `RH04`）、超捷股份（FY25 人形紧固件仅 `173 万` 占 `0.20%`，H1 扣非 `-58.3%`）、矩子科技（PCB/SMT 机器视觉检测，H1 `+8.94%`，触发 `RH04`）、**东土科技**（半年报 p.20 披露智能机器人通用电子架构已获千万级订单并小批量供货，但已确认收入金额 `UNKNOWN`，且 H1 总营收 `-20.78%`、扣非巨亏 `-1.47 亿`、`RH01+RH06` 双警报）。
- **`OBSERVE_DEFER`（3 家）**：萤石网络（智能服务机器人 FY25 仅占 `1.93%`、`-31.48%`、毛利率 `8.65%`，9M 三季报未拆产品且触发 `RH04` OCF `-1.35 亿`）、赛象科技（机器人 H1 暴跌 `-64.30%` 至 `186 万`，触发 `RH05`）、博科测试（汽车/伺服液压测试主业，虽半年报 p.17-18 已开发出关节模组/灵巧手/整机等具身机器人检测设备，但销售收入未核实/`UNKNOWN` 且触发 `RH04`）。

## 三、放行纪律

本包为 `SELF_CHECK`，不冒充独立验收，不放行 `R01`，不触碰 `#53`（保持 `OPEN`）；须经 Codex 干净 worktree 独立验收（含 V04 PDF 逐页实证）后再推进昊志机电/固高科技进 R01。
"""
    write_lf_text(OUT_DIR / "handoff.md", handoff_md)

    deliverables = [
        "runs/issues/R00/tier3_t1/tier3_t1_batch_dispatch.csv",
        "runs/issues/R00/tier3_t1/tier3_t1_register.csv",
        "runs/issues/R00/tier3_t1/tier3_t1_evidence_quotes.csv",
        "runs/issues/R00/tier3_t1/handoff.md",
    ]
    inputs_meta = [{"path": p, "bytes": len(read_lf_bytes(ROOT / p)), "sha256": sha256_bytes(read_lf_bytes(ROOT / p))} for p in INPUT_PATHS]
    deliv_meta = [{"path": p, "bytes": len((ROOT / p).read_bytes()), "sha256": sha256_bytes((ROOT / p).read_bytes())} for p in deliverables]
    root_digest = sha256_bytes(
        "\n".join(f"{d['path']}:{d['sha256']}" for d in sorted(deliv_meta, key=lambda x: x["path"])).encode("utf-8")
    )
    manifest = {
        "issue_key": "R00_TIER3_T1",
        "parent_issue_number": 44,
        "fixed_now": FIXED_NOW,
        "knowledge_as_of": KNOWLEDGE_AS_OF,
        "inputs": inputs_meta,
        "deliverables": deliv_meta,
        "manifest_root_digest": root_digest,
    }
    write_lf_text(OUT_DIR / "manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")

    review = {
        "issue_key": "R00_TIER3_T1",
        "parent_issue_number": 44,
        "generated_at": FIXED_NOW,
        "knowledge_as_of": KNOWLEDGE_AS_OF,
        "review_nature": "SELF_CHECK",
        "decision": "SELF_CHECK_PASS_WITH_LIMITS",
        "companies_count": len(COMPANIES),
        "quotes_count": len(quote_rows),
        "advance_to_r01": len(adv),
        "observe_hold": len(hold),
        "observe_defer": len(defer),
        "R01_released": False,
        "issue_53_touched": False,
        "issue_53_status": "OPEN",
        "manifest_root_digest": root_digest,
    }
    write_lf_text(OUT_DIR / "review.json", json.dumps(review, ensure_ascii=False, indent=2) + "\n")

    print(f"R00_TIER3_T1 built: 10 companies (ADV={len(adv)}, HOLD={len(hold)}, DEFER={len(defer)}, quotes={len(quote_rows)}) | root={root_digest[:12]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
