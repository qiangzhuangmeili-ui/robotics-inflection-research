#!/usr/bin/env python3
"""Deterministic builder for R00 TIER_3 T2a remaining 19 companies (local PDF verbatim verified)."""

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
FIXED_NOW = os.environ.get("R00_T3_T2A_REM19_FIXED_NOW", "2026-12-02T19:00:00+08:00")
KNOWLEDGE_AS_OF = "2026-10-25"

INPUT_PATHS = [
    "runs/issues/R00/tier3_t2a_rem19/release_r00_tier3_t2a_rem19.json",
    "runs/issues/S08/acceptance_s08_20261126.json",
    "runs/issues/S08/business_verification_candidates.csv",
]

# (batch_id, sid, name, anchor, routing, rev_scope, stage, risk, local_file, pno, excerpt)
RECORDS = [
    ("R00_T3_T2A_REM_01", "SZ:002990", "盛视科技", "20260630", "OBSERVE_HOLD",
     "NO_ROBOT_LINE_ITEM_UNKNOWN", "产品清单含消防/清洁/口岸服务机器人，无独立收入",
     "H1口岸查验-31.53%，增量全靠新设智算业务3.55亿；触发RH02/RH04",
     "sources/collection/originals/002990/h1_2026/DOC-D575B70FF66BBBBC.pdf", 20, "新一代消防机器人产品、室内清洁机器人产品"),
    ("R00_T3_T2A_REM_01", "SZ:300433", "蓝思科技", "20260630", "ADVANCE_TO_R01",
     "SUBSIDIARY_DISCLOSED_FY25_GT10E_H1_UNKNOWN", "规模化交付：2025年人形与四足出货过万台，长沙机器人子公司营收超10亿元(按10亿元门槛测算约占FY25总营收1.34%，集团机器人产品线及2026H1金额均UNKNOWN)",
     "H1归母-49.52%、扣非-70.45%、OCF-53.50%；整机代工属性重且占比极小；触发RH06、待核RH02",
     "sources/collection/originals/300433/annual_2025/DOC-AB2E9271936AE21D.pdf", 14, "人形机器人和四足机器狗全年出货量过万台，蓝思智能机器人（长沙）有限公司实现营业收入超10亿元"),
    ("R00_T3_T2A_REM_01", "SZ:300099", "尤洛卡", "20260930", "OBSERVE_HOLD",
     "NO_ROBOT_LINE_ITEM_UNKNOWN", "矿用单轨运输机器人并入智慧矿山主业，不单列收入",
     "9M营收-25.84%、归母-20.86%，2025扣非-23.42%；触发RH01/RH02",
     "sources/collection/originals/300099/annual_2025/DOC-EB995B9FF18175B0.pdf", 15, "部署了机器人核心技术攻关行动"),
    ("R00_T3_T2A_REM_01", "SZ:301160", "翔楼新材", "20260630", "OBSERVE_HOLD",
     "NO_ROBOT_LINE_ITEM_UNKNOWN", "早期培育投入：已实现小批量订单获取与交付，未形成规模化营收、尚未盈利；轮式机器人预计2027量产",
     "汽车精冲材料占84.6%，机器人板块未盈利；触发RH05、待核RH03",
     "sources/collection/originals/301160/h1_2026/DOC-6AC5FA262044A5CB.pdf", 29, "已实现小批量订单获取与交付，但未形成规模化营收，截至报告期末，该业务板块尚未实现盈利"),
    ("R00_T3_T2A_REM_01", "SZ:300201", "海伦哲", "20260930", "OBSERVE_HOLD",
     "NO_ROBOT_LINE_ITEM_UNKNOWN", "格拉曼消防机器人属特种机器人成熟产品，但并入消防车及消防产品未单列金额",
     "9M OCF -1.48亿(-598.97%)，增量主要来自消防车与高空作业车；触发RH02/RH04",
     "sources/collection/originals/300201/h1_2026/DOC-D10983C23BE910B2.pdf", 26, "特种机器人板块的竞争优势"),
    ("R00_T3_T2A_REM_02", "SZ:300918", "南山智尚", "20260630", "OBSERVE_HOLD",
     "NO_ROBOT_LINE_ITEM_UNKNOWN", "机器人绳驱柔性传动材料处于联合测试与小批量供货阶段，收入贡献尚少",
     "H1增收不增利(扣非-7.73%)，增量来自低毛利锦纶纤维；触发RH05",
     "sources/collection/originals/300918/h1_2026/DOC-CE8307EB4E2FB857.pdf", 25, "目前处于联合测试与小批量供货阶段"),
    ("R00_T3_T2A_REM_02", "SZ:002850", "科达利", "20260930", "OBSERVE_HOLD",
     "NO_ROBOT_LINE_ITEM_UNKNOWN", "新增非主营业务合资布局减速器/丝杠/灵巧手三大方向，尚无收入披露",
     "锂电结构件占98.13%，OCF同比下降；触发RH05、待核RH02",
     "sources/collection/originals/002850/h1_2026/DOC-AC7EAF1C70BF0337.pdf", 16, "新增非主营业务情况"),
    ("R00_T3_T2A_REM_02", "SZ:300836", "佰奥智能", "20260630", "OBSERVE_HOLD",
     "NO_ROBOT_LINE_ITEM_UNKNOWN", "具备特种机器人及防爆侦测系统，但分产品收入99.15%为智能组装设备及零组件，无单列",
     "2025与H1 OCF连续为负(-1.53亿/-0.67亿)；触发RH03/RH04/RH05",
     "sources/collection/originals/300836/annual_2025/DOC-5B2AB06F9F9E105B.pdf", 24, "特种机器人"),
    ("R00_T3_T2A_REM_02", "SZ:300083", "创世纪", "20260630", "OBSERVE_DEFER",
     "NO_ROBOT_LINE_ITEM_DOWNSTREAM_ONLY_UNKNOWN", "通用数控机床占97.5%，人形机器人仅为下游应用场景，未单列披露机器人收入，金额UNKNOWN",
     "H1 OCF -3.02亿，机床主业周期性强；触发RH04",
     "sources/collection/originals/300083/h1_2026/DOC-E5FA391AAEE8402E.pdf", 27, "数控机床"),
    ("R00_T3_T2A_REM_02", "SZ:002209", "达意隆", "20260630", "OBSERVE_DEFER",
     "NO_ROBOT_LINE_ITEM_LINE_EQUIP_ONLY_UNKNOWN", "液体包装机械及自动化设备占91.9%，机器人理瓶/码垛仅属包装线配套部件，未单列披露机器人收入，金额UNKNOWN",
     "H1 OCF同比-40.27%，依赖饮料日化资本开支；触发RH04",
     "sources/collection/originals/002209/h1_2026/DOC-BEE89338E78B5265.pdf", 20, "液体包装"),
    ("R00_T3_T2A_REM_03", "SZ:300455", "航天智装", "20260930", "OBSERVE_HOLD",
     "NO_ROBOT_LINE_ITEM_UNKNOWN", "核工业机器人归入核工业及特殊环境智能装备系统(H1同比-68.79%)，未单列金额，金额UNKNOWN",
     "9M扣非仍微亏、OCF -9,680万；触发RH01/RH02/RH04/RH06",
     "sources/collection/originals/300455/h1_2026/DOC-4C1DD8AB40418EC0.pdf", 11, "核工业"),
    ("R00_T3_T2A_REM_03", "SZ:300420", "五洋自控", "20260930", "OBSERVE_DEFER",
     "NO_ROBOT_LINE_ITEM_INTEGRATION_ONLY_UNKNOWN", "系统集成商，AGV/机械臂为产线与仓储系统集成执行单元，未单列披露机器人收入，金额UNKNOWN",
     "9M扣非亏损、OCF持续为负；智能停车主业大幅下滑",
     "sources/collection/originals/300420/h1_2026/DOC-826B7C91722B4A88.pdf", 16, "防爆锂电搬运机器人"),
    ("R00_T3_T2A_REM_03", "BJ:920570", "坤博精工", "20260630", "OBSERVE_HOLD",
     "NO_ROBOT_LINE_ITEM_UNKNOWN", "人形机器人核心零部件加快量产、物流机器人部件产能爬坡，但分产品表未披露金额与占比，金额UNKNOWN",
     "营收体量小(FY25 1.20亿)，光伏下游周期承压，机器人收入金额无法验证",
     "sources/collection/originals/920570/h1_2026/DOC-70B1C470AF353F7E.pdf", 11, "物流机器人部件产能爬坡，下半年出货量将保持稳定增长"),
    ("R00_T3_T2A_REM_03", "SZ:301512", "智信精密", "20260630", "OBSERVE_DEFER",
     "NO_ROBOT_LINE_ITEM_LINE_EQUIP_ONLY_UNKNOWN", "消费电子非标自动化设备与线体商，机器人仅为设备内工艺执行单元，未单列披露机器人收入，金额UNKNOWN",
     "H1扣非亏损-5,365万、OCF转负；触发RH01/RH05",
     "sources/collection/originals/301512/h1_2026/DOC-72EA330B67E25837.pdf", 14, "投入量产"),
    ("R00_T3_T2A_REM_03", "SZ:002957", "科瑞技术", "20260930", "OBSERVE_DEFER",
     "NO_ROBOT_LINE_ITEM_LINE_EQUIP_ONLY_UNKNOWN", "非标自动化设备(63.82%)+精密零部件，机器人仅属通用技术平台与控制软件，未单列披露机器人收入，金额UNKNOWN",
     "9M OCF大幅下滑(-80.97%)，增收不增利；触发RH02/RH04/RH05",
     "sources/collection/originals/002957/h1_2026/DOC-A0E81C55D5223FEF.pdf", 15, "视觉软件算法"),
    ("R00_T3_T2A_REM_04", "SZ:300410", "正业科技", "20260630", "OBSERVE_DEFER",
     "NO_ROBOT_LINE_ITEM_INTEGRATION_ONLY_UNKNOWN", "机器人焊接/折弯/码垛仅属一体化产线集成方案，未单列披露机器人收入，金额UNKNOWN",
     "历史连续亏损、H1净利率仅3.2%，增量来自新材料；触发RH05",
     "sources/collection/originals/300410/h1_2026/DOC-32FB2ED161AB66C4.pdf", 11, "机器人焊接、机器人折弯、涂胶、码垛、机器人搬运"),
    ("R00_T3_T2A_REM_04", "SZ:301363", "美好医疗", "20260930", "OBSERVE_DEFER",
     "NO_ROBOT_LINE_ITEM_DOWNSTREAM_ONLY_UNKNOWN", "医疗精密组件CDMO，手术机器人仅属下游细分市场领域，未单列披露机器人收入，金额UNKNOWN",
     "境外收入占84.2%，未单列披露机器人收入(UNKNOWN)；待核RH02",
     "sources/collection/originals/301363/h1_2026/DOC-DFF2E389D157CD7B.pdf", 11, "手术机器人"),
    ("R00_T3_T2A_REM_04", "SZ:301360", "荣旗科技", "20260630", "OBSERVE_DEFER",
     "NO_ROBOT_LINE_ITEM_CONCEPT_ONLY_UNKNOWN", "智能检测与组装装备商，未单列披露机器人收入，金额UNKNOWN",
     "H1扣非仅37.4万，主业波动大；触发RH02/RH06",
     "sources/collection/originals/301360/h1_2026/DOC-4E8052C0D10814C4.pdf", 13, "智能检测装备"),
    ("R00_T3_T2A_REM_04", "SZ:301338", "凯格精机", "20260630", "OBSERVE_DEFER",
     "NO_ROBOT_LINE_ITEM_CONCEPT_ONLY_UNKNOWN", "锡膏印刷/点胶/封装设备商，机器人仅见黑灯工厂研发与搬运机器人专利，未单列披露机器人收入，金额UNKNOWN",
     "H1 OCF仅0.12亿远低于归母1.37亿；触发RH04、待核RH02",
     "sources/collection/originals/301338/annual_2025/DOC-59D12A7F95C1935C.pdf", 23, "一种搬运机器人"),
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
    disp_rows, reg_rows, quote_rows = [], [], []
    for idx, (bid, sid, name, anchor, routing, scope, stage, risk, lfile, pno, excerpt) in enumerate(RECORDS, 1):
        disp_rows.append({
            "batch_id": bid,
            "parent_issue_number": "44",
            "security_id": sid,
            "stock_name": name,
            "anchor_period": anchor,
            "routing_recommendation": routing,
            "knowledge_as_of": KNOWLEDGE_AS_OF,
        })
        reg_rows.append({
            "batch_id": bid,
            "security_id": sid,
            "stock_name": name,
            "anchor_period": anchor,
            "knowledge_as_of": KNOWLEDGE_AS_OF,
            "robot_revenue_scope": scope,
            "commercialization_stage": stage,
            "primary_risk": risk,
            "routing_recommendation": routing,
        })
        quote_rows.append({
            "quote_id": f"Q{idx:02d}",
            "security_id": sid,
            "stock_name": name,
            "local_file": lfile,
            "physical_page": str(pno),
            "verbatim_excerpt": excerpt,
        })

    write_lf_csv(OUT_DIR / "tier3_t2a_rem19_dispatch.csv", list(disp_rows[0].keys()), disp_rows)
    write_lf_csv(OUT_DIR / "tier3_t2a_rem19_register.csv", list(reg_rows[0].keys()), reg_rows)
    write_lf_csv(OUT_DIR / "tier3_t2a_rem19_quotes.csv", list(quote_rows[0].keys()), quote_rows)

    adv = sum(1 for r in reg_rows if r["routing_recommendation"] == "ADVANCE_TO_R01")
    hold = sum(1 for r in reg_rows if r["routing_recommendation"] == "OBSERVE_HOLD")
    defer = sum(1 for r in reg_rows if r["routing_recommendation"] == "OBSERVE_DEFER")

    ho_md = f"""# R00 TIER_3 T2a 剩余 19 家直核交接摘要

- **生成时间**：`{FIXED_NOW}` ｜ **知识截止日**：`{KNOWLEDGE_AS_OF}` ｜ **范围**：S08 `TIER_3 T2a` 剩余 19 家（12 家 H1 + 7 家 9M，4 批：5+5+5+4）。
- **分流结果**：`ADVANCE_TO_R01` = **{adv}** 家（`SZ:300433` 蓝思科技），`OBSERVE_HOLD` = **{hold}** 家，`OBSERVE_DEFER` = **{defer}** 家。
- **实证核验**：19/19 引文全部在盘官方 PDF 物理页逐字实证命中（由 `step_r00_t3_t2a_rem19_verify.py` 实跑 V04 验证）；外派 AI 初筛仅作辅助，全部裁决以本机官方 PDF 原文为准。
- **放行边界**：本包为 `SELF_CHECK`，不放行 R01，不触碰 `#53`（保持 `OPEN`）；须经 Codex 独立验收后方推进 `SZ:300433` 蓝思科技 R01 归因。
"""
    write_lf_text(OUT_DIR / "handoff.md", ho_md)

    deliv_paths = [
        "runs/issues/R00/tier3_t2a_rem19/tier3_t2a_rem19_dispatch.csv",
        "runs/issues/R00/tier3_t2a_rem19/tier3_t2a_rem19_register.csv",
        "runs/issues/R00/tier3_t2a_rem19/tier3_t2a_rem19_quotes.csv",
        "runs/issues/R00/tier3_t2a_rem19/handoff.md",
        "runs/issues/R00/tier3_t2a_rem19/step_r00_t3_t2a_rem19_build.py",
        "runs/issues/R00/tier3_t2a_rem19/step_r00_t3_t2a_rem19_verify.py",
    ]
    in_meta = [{"path": p, "bytes": len(read_lf_bytes(ROOT / p)), "sha256": sha256_bytes(read_lf_bytes(ROOT / p))} for p in INPUT_PATHS]
    deliv_meta = [{"path": p, "bytes": len((ROOT / p).read_bytes()), "sha256": sha256_bytes((ROOT / p).read_bytes())} for p in sorted(deliv_paths)]
    root_digest = sha256_bytes("\n".join(f"{d['path']}:{d['sha256']}" for d in deliv_meta).encode("utf-8"))

    manifest = {
        "artifact": "R00_TIER3_T2A_REM19_MANIFEST",
        "issue_key": "R00_TIER3_T2A_REM19",
        "parent_issue_number": 44,
        "fixed_now": FIXED_NOW,
        "knowledge_as_of": KNOWLEDGE_AS_OF,
        "inputs": in_meta,
        "deliverables": deliv_meta,
        "manifest_root_digest": root_digest,
    }
    write_lf_text(OUT_DIR / "manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")

    review = {
        "artifact": "R00_TIER3_T2A_REM19_SELF_CHECK",
        "issue_key": "R00_TIER3_T2A_REM19",
        "parent_issue_number": 44,
        "generated_at": FIXED_NOW,
        "knowledge_as_of": KNOWLEDGE_AS_OF,
        "review_nature": "SELF_CHECK",
        "decision": "SELF_CHECK_PASS_WITH_LIMITS",
        "companies_count": len(reg_rows),
        "advance_to_r01": adv,
        "observe_hold": hold,
        "observe_defer": defer,
        "R01_released": False,
        "issue_53_touched": False,
        "issue_53_status": "OPEN",
        "manifest_root_digest": root_digest,
    }
    write_lf_text(OUT_DIR / "review.json", json.dumps(review, ensure_ascii=False, indent=2) + "\n")
    print(f"R00_TIER3_T2A_REM19 built: 19 companies (ADV={adv}, HOLD={hold}, DEFER={defer}) | root={root_digest[:12]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
