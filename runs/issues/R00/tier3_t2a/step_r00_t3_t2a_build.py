#!/usr/bin/env python3
"""Deterministic builder for R00 TIER_3 T2a Top-10 (Batch 3 + Batch 4, local direct PDF audit)."""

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
FIXED_NOW = os.environ.get("R00_T3_T2A_FIXED_NOW", "2026-12-02T13:20:00+08:00")
KNOWLEDGE_AS_OF = "2026-10-25"

INPUT_PATHS = [
    "runs/issues/R00/tier3_t2a/release_r00_tier3_t2a.json",
    "runs/issues/S08/acceptance_s08_20261126.json",
    "runs/issues/S08/business_verification_candidates.csv",
    "runs/issues/S05/quality_flags.csv",
    "runs/collection/collection_index.csv",
]

COMPANIES = [
    {
        "batch_id": "R00_T3_BATCH_03",
        "prescan_group": "T2a_ZERO_TRIGGER_TOP5",
        "security_id": "SZ:300748",
        "stock_name": "金力永磁",
        "anchor_period": "20260630",
        "robot_exposure_verdict": "DIRECT_DOWNSTREAM_MIXED_DISCLOSED",
        "commercial_stage_verdict": "DESIGN_WIN_PREP_AND_SMALL_BATCH_EMBODIED",
        "robot_revenue_separately_disclosed": "MIXED_DOWNSTREAM_LINE",
        "fy2025_robot_related_line": "机器人及工业伺服电机领域实现销售收入3.00亿元(+45.19%，占总营收3.89%)；并配合世界知名科技公司进行具身机器人电机转子研发且有小批量交付，年报p12",
        "anchor_robot_related_line": "2026H1机器人及工业伺服电机领域实现销售收入2.61亿元(+96.40%，占总营收5.61%)；已获世界知名科技公司具身机器人电机转子项目定点并小批量交付(纯具身收入UNKNOWN)，半年报p10/p12",
        "s05_risk_summary": "0项RH触发，仅RH02待核；2026H1营收46.49亿(+32.57%)、扣非3.99亿(+70.31%)、OCF 12.06亿(M08=2.61)",
        "routing_recommendation": "ADVANCE_TO_R01",
        "one_sentence_summary": "0风险触发且现金流优异，明确单列“机器人及工业伺服电机”下游收入（H1 2.61亿/+96.40%）并获国际知名科技公司具身机器人电机转子定点与小批量交付，建议带混合下游口径限制进R01。",
        "quotes": [
            ("annual_2025", 12, "FY25_ROBOT_REV", "涵盖全球多家工业机器人伺服电机厂商"),
            ("h1_2026", 12, "H1_ROBOT_REV", "公司机器人及工业伺服电机领域实现销售收入2.61亿元，同比增长96.40%"),
        ],
    },
    {
        "batch_id": "R00_T3_BATCH_03",
        "prescan_group": "T2a_ZERO_TRIGGER_TOP5",
        "security_id": "SZ:300432",
        "stock_name": "富临精工",
        "anchor_period": "20260630",
        "robot_exposure_verdict": "DESIGN_WIN_AND_CAPACITY_UNQUANTIFIED",
        "commercial_stage_verdict": "DESIGN_WIN_AND_CAPACITY_LAYOUT",
        "robot_revenue_separately_disclosed": "NO",
        "fy2025_robot_related_line": "主业为锂电池正极材料(69.05%)及汽车零部件；2025年报p25披露机器人电关节类获取科技巨头公司的四足关节、人形关节项目定点，未单列机器人收入(UNKNOWN)",
        "anchor_robot_related_line": "2026H1新设全资子公司班巧智能推进智能机器人产业化，但分产品仍为锂电正极(93.21亿)与汽车零部件(17.10亿)，机器人收入金额UNKNOWN，半年报p17/p19",
        "s05_risk_summary": "0项RH触发，仅RH02待核；2026H1营收110.48亿(+90.06%)、扣非2.70亿(+122.53%)、OCF 12.72亿",
        "routing_recommendation": "OBSERVE_HOLD",
        "one_sentence_summary": "0风险触发且已获科技巨头四足/人形关节项目定点并新设班巧智能布局专线产能，但尚无机器人独立收入或批量交付金额披露(UNKNOWN)，暂归OBSERVE_HOLD待收入兑现。",
        "quotes": [
            ("annual_2025", 25, "FY25_ROBOT_DESIGN_WIN", "机器人电关节类，获取科技巨头公司的四足关节、人形关节项目定点"),
            ("h1_2026", 8, "H1_MAJOR_FIN", "11,048,243,248.85"),
            ("h1_2026", 19, "H1_ROBOT_LAYOUT", "公司新设全资子公司班巧智能"),
        ],
    },
    {
        "batch_id": "R00_T3_BATCH_03",
        "prescan_group": "T2a_ZERO_TRIGGER_TOP5",
        "security_id": "SZ:300224",
        "stock_name": "正海磁材",
        "anchor_period": "20260630",
        "robot_exposure_verdict": "MASS_PROD_ORDERS_UNQUANTIFIED_REV",
        "commercial_stage_verdict": "MASS_PRODUCTION_ORDERS_UNQUANTIFIED_REV",
        "robot_revenue_separately_disclosed": "NO",
        "fy2025_robot_related_line": "高性能钕铁硼永磁材料高度匹配空心杯/无框力矩电机需求，与德国FAULHABER合作二十年，未单列机器人收入(UNKNOWN)，年报p15",
        "anchor_robot_related_line": "2026H1半年报p12明确披露“截至本报告披露日，公司对全球知名人形机器人客户的相关订单已进入有序量产阶段”，但未单列机器人领域销售收入金额(UNKNOWN)",
        "s05_risk_summary": "0项RH触发，仅RH02待核；2026H1营收34.54亿(+12.98%)、扣非1.29亿(+29.73%)、OCF 1.50亿",
        "routing_recommendation": "OBSERVE_HOLD",
        "one_sentence_summary": "0风险触发，已披露对全球知名人形机器人客户订单进入有序量产阶段，但未像金力永磁单列机器人下游销售金额(UNKNOWN)，归入OBSERVE_HOLD待收入规模披露。",
        "quotes": [
            ("h1_2026", 7, "H1_MAJOR_FIN", "3,454,436,195.66"),
            ("h1_2026", 12, "H1_ROBOT_MASS_PROD", "公司对全球知名人形机器人客户的相关订单已进入有序量产阶段"),
        ],
    },
    {
        "batch_id": "R00_T3_BATCH_03",
        "prescan_group": "T2a_ZERO_TRIGGER_TOP5",
        "security_id": "SZ:300488",
        "stock_name": "恒锋工具",
        "anchor_period": "20260630",
        "robot_exposure_verdict": "UPSTREAM_TOOLING_UNQUANTIFIED",
        "commercial_stage_verdict": "CAPACITY_EXPANSION_UNQUANTIFIED_REV",
        "robot_revenue_separately_disclosed": "NO",
        "fy2025_robot_related_line": "硬质合金特小模数齿轮刀具应用于人形机器人关节RV/谐波减速器加工，针对性扩充高端刀具产能，未单列机器人收入(UNKNOWN)，年报p12/p21",
        "anchor_robot_related_line": "2026H1随人形减速器/行星滚柱丝杠中小批量投产，定制化精密刀具需求增长并引进设备扩产，未单列机器人相关收入(UNKNOWN)，半年报p16",
        "s05_risk_summary": "0项RH触发，仅RH02待核；2026H1营收3.84亿(+13.64%)、扣非9,388万(+51.33%)、OCF 7,933万",
        "routing_recommendation": "OBSERVE_HOLD",
        "one_sentence_summary": "0风险触发且盈利增长稳健，作为人形减速器/行星滚柱丝杠加工用精密刀具上游供应商积极扩产，但未单列机器人相关刀具收入(UNKNOWN)，归入OBSERVE_HOLD。",
        "quotes": [
            ("h1_2026", 7, "H1_MAJOR_FIN", "383,665,393.78"),
            ("h1_2026", 16, "H1_ROBOT_TOOLING", "关键传动部件行星滚柱丝杠、精密减速器、灵巧手等进入中小批量投产，带来精密刀具定制化需求增长"),
        ],
    },
    {
        "batch_id": "R00_T3_BATCH_03",
        "prescan_group": "T2a_ZERO_TRIGGER_TOP5",
        "security_id": "SZ:300552",
        "stock_name": "万集科技",
        "anchor_period": "20260630",
        "robot_exposure_verdict": "LIDAR_DESIGN_WIN_UNQUANTIFIED",
        "commercial_stage_verdict": "EMBODIED_DESIGN_WIN_UNQUANTIFIED_REV",
        "robot_revenue_separately_disclosed": "NO",
        "fy2025_robot_related_line": "激光雷达业务整体收入1.41亿(+48.11%，含交通/车载/机器人，纯机器人未拆)，年报p2/p24",
        "anchor_robot_related_line": "2026H1半年报p17按产品线分列：具身智能机器人用激光雷达已实现维他动力/墨甲智能/魔法原子定点供货（同页另列特种装备雷达小批量交付，不混同；p12属行业描述）；纯机器人雷达收入UNKNOWN；H1扣非-3,870万、OCF -9,185万，半年报p9/p17",
        "s05_risk_summary": "0项RH触发(M08因归母亏损-3,213万不适用)、RH02待核；连续三年及2026H1深度亏损",
        "routing_recommendation": "OBSERVE_HOLD",
        "one_sentence_summary": "具身机器人用激光雷达已实现维他动力/墨甲智能/魔法原子定点供货，但纯机器人雷达收入未单列(UNKNOWN)，且公司连续三年及2026H1扣非亏损(-3,870万)、OCF为负(-9,185万)，归入OBSERVE_HOLD。",
        "quotes": [
            ("h1_2026", 9, "H1_MAJOR_FIN", "487,934,579.99"),
            ("h1_2026", 17, "H1_ROBOT_LIDAR", "公司已实现维他动力、墨甲智能、魔法原子等头部企业定点供货"),
        ],
    },
    {
        "batch_id": "R00_T3_BATCH_04",
        "prescan_group": "T2a_HIGH_FREQ_CORE5",
        "security_id": "SH:603638",
        "stock_name": "艾迪精密",
        "anchor_period": "20260930",
        "robot_exposure_verdict": "DIRECT_ROBOT_BIZ_TINY_SHARE",
        "commercial_stage_verdict": "MASS_PRODUCTION_REVENUE",
        "robot_revenue_separately_disclosed": "YES_TEXT_H1_ONLY",
        "fy2025_robot_related_line": "通过全资子公司艾迪艾创布局工业用多轴机器人及RV减速机，艾迪传动布局滚珠/行星滚柱丝杠，年报p15/p23",
        "anchor_robot_related_line": "9M独立财务锚点(9M集团总营收33.25亿/+40.05%、扣非4.17亿/+43.38%，三季报未拆产品)；2026H1半年报p26披露公司机器人业务对外销售收入2,688.82万元(约占H1集团收入22.62亿的1.19%，其中工业机器人本体占约72.30%)",
        "s05_risk_summary": "触发RH04(M08=0.375，9M OCF 1.63亿/-64.57%)；主业为液压件与液压破碎锤",
        "routing_recommendation": "OBSERVE_HOLD",
        "one_sentence_summary": "公司通过艾迪艾创布局工业机器人本体与RV减速机，但H1机器人业务对外销售收入仅2,688.82万（占同期集团收入约1.19%），且9M触发RH04，暂归OBSERVE_HOLD待放量。",
        "quotes": [
            ("h1_2026", 26, "H1_ROBOT_REV", "销售收入2,688.82万元"),
            ("q3_2026", 1, "9M_MAJOR_FIN", "3,325,205,433.33"),
        ],
    },
    {
        "batch_id": "R00_T3_BATCH_04",
        "prescan_group": "T2a_HIGH_FREQ_CORE5",
        "security_id": "SZ:300953",
        "stock_name": "震裕科技",
        "anchor_period": "20260630",
        "robot_exposure_verdict": "DIRECT_SELF_DISCLOSED_TINY_SHARE",
        "commercial_stage_verdict": "SMALL_BATCH_SUPPLY_TINY_REV",
        "robot_revenue_separately_disclosed": "NO",
        "fy2025_robot_related_line": "主业为精密结构件(81.30%)及模具；布局反向式行星滚柱丝杠、线性执行器、灵巧手精密件，年报p13/p22",
        "anchor_robot_related_line": "2026H1半年报p16披露线性执行器模组与反向式行星滚柱丝杠面向国内本体厂实现小批量供货、送样、技术交流等，灵巧手精密零部件已对国内知名本体厂实现小批量供货；但p12明确自述“报告期内公司人形机器人相关产品实现经营收入占公司营业收入极低”(具体金额UNKNOWN)",
        "s05_risk_summary": "触发RH04(M08=0.140，H1 OCF 5,917万/-66.07% vs 归母4.23亿)；H1营收63.94亿(+58.01%)、扣非4.12亿(+108.37%)",
        "routing_recommendation": "OBSERVE_HOLD",
        "one_sentence_summary": "线性执行器/行星滚柱丝杠与灵巧手部件已实现小批量供货并获头部客户验证，但半年报p12明确披露当前收入占比极低（金额UNKNOWN），且触发RH04现金流背离，归入OBSERVE_HOLD。",
        "quotes": [
            ("h1_2026", 8, "H1_MAJOR_FIN", "6,394,440,075.91"),
            ("h1_2026", 12, "H1_ROBOT_REV_LIMIT", "报告期内公司人形机器人相关产品实现经营收入占公司营业收入极低"),
            ("h1_2026", 16, "H1_ROBOT_SMALL_BATCH", "灵巧手精密零部件已对国内知名本体厂家实现小批量供货"),
        ],
    },
    {
        "batch_id": "R00_T3_BATCH_04",
        "prescan_group": "T2a_HIGH_FREQ_CORE5",
        "security_id": "SZ:301261",
        "stock_name": "恒工精密",
        "anchor_period": "20260630",
        "robot_exposure_verdict": "CORE_COMP_BATCH_UNQUANTIFIED",
        "commercial_stage_verdict": "BATCH_AND_SMALL_BATCH_UNQUANTIFIED_REV",
        "robot_revenue_separately_disclosed": "NO",
        "fy2025_robot_related_line": "年报p15披露RV减速器连铸核心部件在北京智同取得批量应用，且谐波减速器刚轮已在国内多家头部减速器企业通过验证并开始小批量交付，未单列机器人收入(UNKNOWN)",
        "anchor_robot_related_line": "2026H1分产品为精密机加工件(4.17亿)与连续铸铁件(2.00亿)，未单列机器人收入(UNKNOWN)；产业基金小比例参股智元0.57%/帕西尼0.65%/银河通用0.81%(不并表)，半年报p12/p22",
        "s05_risk_summary": "触发RH04(M08=-0.575，H1 OCF -5,964万)与RH05(M04毛利率-3.19pp)双警报",
        "routing_recommendation": "OBSERVE_HOLD",
        "one_sentence_summary": "RV减速器部件在北京智同批量应用且谐波刚轮小批量交付，但未单列机器人相关收入(UNKNOWN)，参股整机厂不足1%不并表，且触发RH04+RH05双警报，归入OBSERVE_HOLD。",
        "quotes": [
            ("annual_2025", 15, "FY25_ROBOT_BATCH", "并在核心客户北京智同取得批量应用"),
            ("annual_2025", 15, "FY25_HARMONIC_BATCH", "谐波减速器刚轮已经在国内多家相对头部减速器企业通过验证并开始小批量交付"),
            ("h1_2026", 12, "H1_NON_CONSOLIDATED", "持股比例分别为0.57%、0.65%、0.81%"),
        ],
    },
    {
        "batch_id": "R00_T3_BATCH_04",
        "prescan_group": "T2a_HIGH_FREQ_CORE5",
        "security_id": "SZ:002009",
        "stock_name": "天奇股份",
        "anchor_period": "20260630",
        "robot_exposure_verdict": "EMBODIED_PROJECT_DELIVERED_UNQUANTIFIED",
        "commercial_stage_verdict": "PROJECT_ACCEPTED_AND_DELIVERED_UNQUANTIFIED_REV",
        "robot_revenue_separately_disclosed": "NO",
        "fy2025_robot_related_line": "主业为汽车智能装备(57.40%)与锂电池循环(17.11%)；布局具身智能数据采集/实训及汽车装配场景，未单列机器人收入(UNKNOWN)，年报p11/p17",
        "anchor_robot_related_line": "2026H1半年报p12披露长城汽车人形机器人在物流场景的应用项目已完成验收，并完成丰田通商/东风猛士/武汉富士康等具身项目产品交付或技术验证，但分产品仍无具身单列收入(UNKNOWN)，半年报p12/p17",
        "s05_risk_summary": "触发RH06(扣非盈利质量警报)；2026H1归母4,505万(-19.32%)、扣非仅1,443万(-8.46%)，FY25扣非-7,970万",
        "routing_recommendation": "OBSERVE_HOLD",
        "one_sentence_summary": "长城汽车人形机器人物流项目已完成验收且多家工业客户交付/验证，但具身智能收入金额未单列(UNKNOWN)，主业扣非体量薄(H1仅1,443万/-8.46%)且触发RH06，维持OBSERVE_HOLD。",
        "quotes": [
            ("h1_2026", 8, "H1_MAJOR_FIN", "1,460,700,859.37"),
            ("h1_2026", 12, "H1_ROBOT_ACCEPTED", "长城汽车人形机器人在物流场景的应用项目已完成验收"),
        ],
    },
    {
        "batch_id": "R00_T3_BATCH_04",
        "prescan_group": "T2a_HIGH_FREQ_CORE5",
        "security_id": "SZ:300007",
        "stock_name": "汉威科技",
        "anchor_period": "20260630",
        "robot_exposure_verdict": "TACTILE_SENSOR_SMALL_BATCH_UNQUANTIFIED",
        "commercial_stage_verdict": "SMALL_BATCH_ORDERS_UNQUANTIFIED_REV",
        "robot_revenue_separately_disclosed": "NO",
        "fy2025_robot_related_line": "传感器业务整体3.91亿(16.22%)、智能仪表11.05亿(45.80%)，未单列机器人传感器收入(UNKNOWN)，年报p60",
        "anchor_robot_related_line": "2026H1传感器业务2.36亿(+25.65%)；控股子公司苏州能斯达柔性触觉产品持续获多家机器人本体厂商小批量订单，但机器人传感器收入金额UNKNOWN，半年报p10-11/p48",
        "s05_risk_summary": "触发RH01+RH02+RH04三警报(H1营收10.66亿/-9.40%、OCF -1.56亿、M08=-2.288)",
        "routing_recommendation": "OBSERVE_HOLD",
        "one_sentence_summary": "控股子公司苏州能斯达柔性触觉传感器已持续获多家机器人本体厂商小批量订单，但未单列机器人收入(UNKNOWN)，且集团H1营收-9.40%、OCF -1.56亿、触发RH01/RH02/RH04三警报，归入OBSERVE_HOLD。",
        "quotes": [
            ("h1_2026", 8, "H1_MAJOR_FIN", "1,066,295,499.54"),
            ("h1_2026", 11, "H1_ROBOT_ORDERS", "柔性触觉产品持续获得多家机器人本体厂商的小批量订单"),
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
    doc_map: dict[tuple[str, str], dict] = {}
    with (ROOT / "runs/collection/collection_index.csv").open("r", encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            doc_map[(r["security_id"], r["slot_id"])] = r

    dispatch_rows, register_rows, quote_rows = [], [], []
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

    write_lf_csv(OUT_DIR / "tier3_t2a_batch_dispatch.csv", list(dispatch_rows[0].keys()), dispatch_rows)
    write_lf_csv(OUT_DIR / "tier3_t2a_register.csv", list(register_rows[0].keys()), register_rows)
    write_lf_csv(OUT_DIR / "tier3_t2a_evidence_quotes.csv", list(quote_rows[0].keys()), quote_rows)

    adv = [c for c in COMPANIES if c["routing_recommendation"] == "ADVANCE_TO_R01"]
    hold = [c for c in COMPANIES if c["routing_recommendation"] == "OBSERVE_HOLD"]
    defer = [c for c in COMPANIES if c["routing_recommendation"] == "OBSERVE_DEFER"]

    handoff_md = f"""# R00 业务核验交接（TIER_3 T2a 精选前 10 家本机直核）

- **生成时间**：`{FIXED_NOW}` ｜ **知识截止日**：`{KNOWLEDGE_AS_OF}` ｜ **外部积分消耗**：`0`
- **范围**：从 `TIER_3 T2a`（29 家高频/自动化装备标的）中精选前 **10 家**（Batch 3：5 家 0 风险触发供应链龙头；Batch 4：5 家高频实体机器人/核心零部件代表；9 家 H1 锚定 + 1 家 9M 锚定）。
- **分流结果**：**{len(adv)} 家晋级 `ADVANCE_TO_R01`**（金力永磁），**{len(hold)} 家 `OBSERVE_HOLD`**（富临精工、正海磁材、恒锋工具、万集科技、艾迪精密、震裕科技、恒工精密、天奇股份、汉威科技），**{len(defer)} 家 `OBSERVE_DEFER`**。

## 一、晋级 `ADVANCE_TO_R01` 的 1 家硬核标的

- **金力永磁 (`SZ:300748`, H1)**：0 项 S05 风险触发（仅 `RH02` 待核）；2026H1 营收 `46.49 亿`（`+32.57%`）、扣非 `3.99 亿`（`+70.31%`）、OCF `12.06 亿`（`M08=2.61`）。半年报 p.12 明确披露**“机器人及工业伺服电机领域实现销售收入 2.61 亿元，同比增长 96.40%”**（FY25 为 `3.00 亿/+45.19%`），并获世界知名科技公司**具身机器人电机转子项目定点且有小批量交付**（纯具身收入 `UNKNOWN`）。R01 重点核查该板块占比（5.61%）与新能源车/空调主业边界。

## 二、其余 9 家 `OBSERVE_HOLD` 关键实证

- **0 触发观察（4 家）**：富临精工（2025 年报 p.25 获科技巨头四足/人形关节项目定点并新设班巧智能，但收入 `UNKNOWN`）、正海磁材（半年报 p.12 对全球知名人形机器人客户订单进入有序量产阶段，但收入 `UNKNOWN`）、恒锋工具（人形减速器/丝杠用精密刀具扩产，收入 `UNKNOWN`）、万集科技（半年报 p.17 具身机器人激光雷达获维他动力/墨甲智能/魔法原子定点供货，收入 `UNKNOWN` 且 H1 扣非 `-3,870 万`）。
- **高频带风险标志观察（5 家）**：艾迪精密（半年报 p.26 公司机器人业务对外销售收入 `2,688.82 万` 占 H1 集团收入约 1.19%，9M 单列为集团财务锚点，`RH04`）、震裕科技（半年报 p.16 线性执行器/丝杠/灵巧手部件已小批量供货，但 p.12 自述人形收入“占比极低”，`RH04`）、恒工精密（年报 p.15 RV 部件在北京智同批量应用且谐波刚轮小批量交付，未单列收入，基金参股整机厂不足 1% 不并表，`RH04+RH05`）、天奇股份（半年报 p.12 长城汽车人形物流项目完成验收且多家客户交付/验证，无单列收入，H1 扣非仅 `1,443 万`，`RH06`）、汉威科技（苏州能斯达柔性触觉传感器获小批量订单但未单列收入，H1 营收 `-9.4%`、`RH01+RH02+RH04`）。

## 三、放行纪律

本包为 `SELF_CHECK`，不冒充独立验收，不放行 `R01`，不触碰 `#53`（保持 `OPEN`）；须经 Codex 干净 worktree 独立验收（含 V04 23/23 PDF 逐页实证）后再并入后续 R01 批次。
"""
    write_lf_text(OUT_DIR / "handoff.md", handoff_md)

    deliverables = [
        "runs/issues/R00/tier3_t2a/tier3_t2a_batch_dispatch.csv",
        "runs/issues/R00/tier3_t2a/tier3_t2a_register.csv",
        "runs/issues/R00/tier3_t2a/tier3_t2a_evidence_quotes.csv",
        "runs/issues/R00/tier3_t2a/handoff.md",
    ]
    inputs_meta = [{"path": p, "bytes": len(read_lf_bytes(ROOT / p)), "sha256": sha256_bytes(read_lf_bytes(ROOT / p))} for p in INPUT_PATHS]
    deliv_meta = [{"path": p, "bytes": len((ROOT / p).read_bytes()), "sha256": sha256_bytes((ROOT / p).read_bytes())} for p in deliverables]
    root_digest = sha256_bytes(
        "\n".join(f"{d['path']}:{d['sha256']}" for d in sorted(deliv_meta, key=lambda x: x["path"])).encode("utf-8")
    )
    manifest = {
        "issue_key": "R00_TIER3_T2A_TOP10",
        "parent_issue_number": 44,
        "fixed_now": FIXED_NOW,
        "knowledge_as_of": KNOWLEDGE_AS_OF,
        "inputs": inputs_meta,
        "deliverables": deliv_meta,
        "manifest_root_digest": root_digest,
    }
    write_lf_text(OUT_DIR / "manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")

    review = {
        "issue_key": "R00_TIER3_T2A_TOP10",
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

    print(f"R00_TIER3_T2A_TOP10 built: 10 companies (ADV={len(adv)}, HOLD={len(hold)}, DEFER={len(defer)}, quotes={len(quote_rows)}) | root={root_digest[:12]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
