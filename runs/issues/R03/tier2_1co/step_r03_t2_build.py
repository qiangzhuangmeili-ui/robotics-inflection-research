#!/usr/bin/env python3
"""Deterministic builder for R03 TIER_2 1-company extension (SZ:002997 瑞鹄模具)."""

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
FIXED_NOW = os.environ.get("R03_T2_FIXED_NOW", "2026-12-02T09:10:00+08:00")
KNOWLEDGE_AS_OF = "2026-10-25"

INPUT_PATHS = [
    "runs/issues/R03/tier2_1co/release_r03_tier2_1co.json",
    "runs/issues/R01/tier2_3co/acceptance_r01_t2_20261202.json",
    "runs/issues/R01/tier2_3co/attribution_review.json",
    "runs/issues/R01/tier2_3co/robot_revenue_scope.csv",
    "runs/issues/R02/acceptance_r02_20261126.json",
    "runs/issues/R02/industry_signals.csv",
    "runs/issues/R02/industry_limits.md",
]

CASE_002997 = {
    "security_id": "SZ:002997",
    "stock_name": "瑞鹄模具",
    "anchor_period": "20260930",
    "r02_topic_id": "R02_T02",
    "knowledge_as_of": KNOWLEDGE_AS_OF,
    "product_line_separation": "已量产混合收入线：模检具、自动化生产线（FY25 21.18亿/+30.36%，占64.34%，毛利率30.03%；2026H1 14.24亿/+20.35%，占76.25%，毛利率31.74%/+1.02pp），核心盈利主体为控股子公司安徽瑞祥工业（汽车白车身焊装自动化产线，H1营收8.31亿/+22.27%、净利1.83亿/+36.30%，占合并净利69.49%）；机器人相关线：全资子公司芜湖瑞祥智能机器人有限公司系2025年新设，2025年报p41确认其在该报告期对整体经营与业绩“未产生重大影响”；另据2026-09-17投资者关系活动记录表（知识截止日前），公司披露与安川联合开发的多款移动协作机器人已批量交付并形成销售收入，但未披露具体金额或子公司归属，纯机器人及举升式合装AMR独立收入仍严格记UNKNOWN；非机器人拖累线：汽车零部件及配件（FY25 10.72亿/+46.99%、毛利率10.45%；2026H1 3.97亿/-9.26%、毛利率暴跌-10.04pp至-0.14%，轻量化子公司H1净亏-2,973.58万）；参股不并表：成飞瑞鹄、大连嘉翔。",
    "two_period_comparable_facts": "9M独立锚定（2025同期 vs 2026同期）：①9M累计：集团总营收29.03亿(+11.48%，上年同期26.04亿)、归母净利3.46亿(-2.63%)、扣非净利3.25亿(-4.80%)、经营现金流3.26亿(+6.32%，S05 M08=0.9422，五项质量指标全部NOT_TRIGGERED)；9M末合同负债18.30亿（年初18.64亿，-1.83%）；9M资产减值损失-2,421.44万（存货跌价准备大增，上年同期-26.61万）、财务费用1,145.88万（汇兑净损失）；②Q3单季：单季营收10.36亿(+10.02%)，归母净利1.05亿(-18.19%)、扣非净利0.99亿(-20.94%)明显转弱（三季报未拆单季分部毛利，具体单季归因属结合H1分部与9M累计减值的推断）；③H1分部与订单另列（9M未拆）：2026H1模检具与自动化生产线14.24亿(+20.35%，毛利率31.74%/+1.02pp)；H1末汽车制造装备在手订单50.79亿（较上年末47.72亿+6.43%）。",
    "alternative_explanations": "①实质仍以汽车焊装装备及高客户集中度为主，纯机器人贡献不可量化：虽2026-09-17披露与安川联合开发的移动协作机器人已批量交付并形成销售收入，但未披露金额与主体归属（纯机器人收入UNKNOWN），且新设芜湖瑞祥智能机器人2025报告期对整体业绩“未产生重大影响”；核心利润仍由瑞祥工业汽车焊装产线贡献，且对关联方奇瑞汽车销售集中度高（2023-2025年由29.38%升至50.49%，2026H1为48.13%；2026-09-30追加1.8亿元为关联交易预计额度，不直接等同已实现占比）；②盈利端呈降速压力而非向上拐点：9M扣非净利同比-4.80%、Q3单季扣非同比-20.94%，结合H1汽车零部件毛利率跌破零线(-0.14%，轻量化子公司亏2,974万)及9M存货跌价减值2,421万，盈利承压特征明确；③营运资金占款上升：9M末应收账款较年初+44.24%至8.98亿、商票推升应收票据至8,406万，后续回款节奏待验。",
    "falsifiers": "F1：2026年报仍不单列机器人系统集成或移动协作机器人/AGV/AMR收入金额与毛利，导致机器人业务贡献持续不可量化；F2：汽车零部件及配件毛利率持续为负且存货跌价减值继续扩大，导致2026全年扣非净利同比转负超10%；F3：关联方奇瑞汽车资本开支放缓导致汽车制造装备在手订单回落至45亿元以下，或应收账款/商票出现大额坏账。",
    "evidence_gaps": "G1：纯机器人系统集成、与安川联合开发的移动协作机器人及AGV/AMR的收入金额、毛利率、主体归属及订单占比全部UNKNOWN；G2：9M三季报未拆分产品分部毛利率，Q3扣非单季-20.94%中汽车装备与汽车零部件各自贡献无法直接核实（仅能由H1分部与9M累计减值推断）；G3：瑞祥智能机器人2026年单体营收与盈亏未披露。",
    "inflection_verdict": "CONDITIONAL_INFLECTION_QUALITY_WATCH",
    "r04_valuation_readiness": "HOLD_UNTIL_QUALITY_OR_SCOPE_CLARIFIED",
    "r04_scenario_constraints": "暂留HOLD（不进入R04机器人主题情景估值）：须先等待（1）定期报告单列移动协作机器人/AGV或机器人系统集成的收入金额、毛利与主体归属；（2）汽车零部件毛利率(-0.14%)止血及扣非净利增速恢复正增长。当前仅归档为优质汽车自动化装备观察标的，不纳入R04机器人拐点估值池。",
}


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def read_lf_bytes(p: pathlib.Path) -> bytes:
    return p.read_bytes().replace(b"\r\n", b"\n")


def write_lf_text(p: pathlib.Path, s: str) -> bytes:
    b = s.replace("\r\n", "\n").encode("utf-8")
    p.write_bytes(b)
    return b


def write_lf_csv(p: pathlib.Path, cols: list[str], rows: list[dict]) -> bytes:
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=cols, lineterminator="\n")
    w.writeheader()
    for r in rows:
        w.writerow(r)
    b = buf.getvalue().encode("utf-8")
    p.write_bytes(b)
    return b


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    # 1. inflection_batch_dispatch.csv
    disp_cols = ["batch_id", "parent_issue", "security_id", "stock_name", "anchor_period", "r02_topic_id", "inflection_verdict", "r04_valuation_readiness", "knowledge_as_of"]
    disp_rows = [{
        "batch_id": "R03_T2_BATCH_01",
        "parent_issue": "47",
        "security_id": CASE_002997["security_id"],
        "stock_name": CASE_002997["stock_name"],
        "anchor_period": CASE_002997["anchor_period"],
        "r02_topic_id": CASE_002997["r02_topic_id"],
        "inflection_verdict": CASE_002997["inflection_verdict"],
        "r04_valuation_readiness": CASE_002997["r04_valuation_readiness"],
        "knowledge_as_of": KNOWLEDGE_AS_OF,
    }]
    write_lf_csv(OUT_DIR / "inflection_batch_dispatch.csv", disp_cols, disp_rows)

    # 2. inflection_cases.csv
    case_cols = list(CASE_002997.keys())
    write_lf_csv(OUT_DIR / "inflection_cases.csv", case_cols, [CASE_002997])

    # 3. counter_evidence.md
    ce_md = f"""# R03 拐点与反证深度审查（TIER_2 扩展：瑞鹄模具 `SZ:002997`）

- **生成时间**：`{FIXED_NOW}` ｜ **知识截止日**：`{KNOWLEDGE_AS_OF}` ｜ **锚定期**：`20260930`（9M 独立锚定）
- **行业对照**：`R02_T02`（工业机器人与自动化系统集成；NBS 工业机器人 2026Q1-Q3 +29.1%、9月回落至 +18.9%）
- **R03 结论**：`CONDITIONAL_INFLECTION_QUALITY_WATCH` ｜ **R04 准入**：**`HOLD_UNTIL_QUALITY_OR_SCOPE_CLARIFIED`**（暂不进入 R04 机器人拐点情景估值）

## 一、产品线分离与同报告期可比事实

- **汽车装备主业扎实**：2026H1 `模检具、自动化生产线` 收入 `14.24 亿元`（`+20.35%`，毛利率 `31.74%` / `+1.02pp`），控股子公司 `安徽瑞祥工业`（焊装自动化产线）贡献合并净利润 `69.49%`（`1.83 亿元` / `+36.30%`）；H1 末汽车制造装备在手订单 `50.79 亿元`（`+6.43%`），9M 末合同负债 `18.30 亿元`，9M 经营现金流 `3.26 亿元`（`M08 = 0.9422`，S05 0 触发）。
- **机器人业务进展与口径边界**：全资子公司 `芜湖瑞祥智能机器人有限公司` 系 2025 年新设，2025 年报 p.41 确认其在该报告期对整体经营与业绩**“未产生重大影响”**；另据 2026-09-17 投资者关系活动记录表（知识截止日前），公司披露与安川联合开发的多款移动协作机器人已批量交付并形成销售收入，但未披露具体金额与子公司归属，纯机器人及 AMR 独立收入仍严格记 `UNKNOWN`。
- **9M/Q3 盈利端承压**：9M 营收 `29.03 亿元`（`+11.48%`），归母净利 `3.46 亿元`（`-2.63%`）、扣非净利 `3.25 亿元`（`-4.80%`）；其中 **Q3 单季归母 `-18.19%`、扣非 `-20.94%`**。结合 2026H1 `汽车零部件及配件` 毛利率跌破零线（`-0.14%`，轻量化子公司亏 `2,974 万`）及 9M 累计资产减值损失增至 `-2,421.44 万`（存货跌价准备）与汇兑净损失，整体盈利承压明确（注：三季报未拆单季分部毛利，对 Q3 单季降幅的具体归因属结合 H1 与 9M 数据的推断）。

## 二、反方解释与可推翻信号

1. **反方 1（主业归属与客户集中风险）**：虽移动协作机器人已披露批量交付，但可归属收入金额仍为 `UNKNOWN`，核心利润仍由汽车白车身焊装自动化装备贡献；且对关联方奇瑞汽车销售集中度高（2023–2025 年销售占比由 `29.38%` 升至 `50.49%`，2026H1 为 `48.13%`；2026-09-30 追加 `1.8 亿元` 为关联交易预计额度，须以同口径已实现数据判断实际集中度）。
2. **反方 2（盈利拐点向下而非向上）**：9M 扣非 `-4.80%`、Q3 单季扣非 `-20.94%`，且 9M 末应收账款较年初 `+44.24%`（`8.98 亿`）、商票推升应收票据至 `8,406 万`。
3. **可推翻条件（解除 `HOLD` 前提）**：仅当后续定期报告（1）单列机器人系统集成或移动协作机器人/AGV 收入金额、毛利率与主体归属；（2）汽车零部件毛利率止血且单季扣非恢复正增长时，方解除 `HOLD` 重新评估 R04 准入。
"""
    write_lf_text(OUT_DIR / "counter_evidence.md", ce_md)

    # 4. handoff.md
    ho_md = f"""# R03 交接摘要（TIER_2 扩展：瑞鹄模具 `SZ:002997`）

- **生成时间**：`{FIXED_NOW}` ｜ **知识截止日**：`{KNOWLEDGE_AS_OF}` ｜ **本次复核范围**：仅限瑞鹄模具（`SZ:002997`）1 家
- **结论**：经反证审查，**瑞鹄模具 (`SZ:002997`) 裁定为 `HOLD_UNTIL_QUALITY_OR_SCOPE_CLARIFIED`，暂不进入 R04 机器人拐点情景估值**。
- **R01→R03 3 家新晋标的推进汇总（供统筹参考，本次验收仅覆盖瑞鹄模具 R03）**：
  - `SZ:300853` 申昊科技：已在 R01（`8d0ff4b` 独立验收）归入 `R03_OBSERVE_OR_DEFER`。
  - `SZ:300161` 华中数控：已在 R01（`8d0ff4b` 独立验收）归入 `R03_OBSERVE_OR_DEFER`。
  - `SZ:002997` 瑞鹄模具：本次 R03 裁定为 `HOLD_UNTIL_QUALITY_OR_SCOPE_CLARIFIED`（移动协作机器人 2026-09-17 披露批量交付但金额 `UNKNOWN`、奇瑞销售占比 2023–2025 升至 50.49% / 2026H1 48.13%、9M/Q3 扣非 -4.80%/-20.94%）。
- **结论**：本次 R03 扩展包无新增标的满足 R04 机器人拐点情景估值准入门槛（既有 R04 4 家核心标的保持不变）；不触碰 `#53`（保持 `OPEN`）。
"""
    write_lf_text(OUT_DIR / "handoff.md", ho_md)

    # 5. manifest.json
    deliverable_files = [
        "runs/issues/R03/tier2_1co/inflection_batch_dispatch.csv",
        "runs/issues/R03/tier2_1co/inflection_cases.csv",
        "runs/issues/R03/tier2_1co/counter_evidence.md",
        "runs/issues/R03/tier2_1co/handoff.md",
    ]
    inputs_meta = []
    for rel in INPUT_PATHS:
        b = read_lf_bytes(ROOT / rel)
        inputs_meta.append({"path": rel, "bytes": len(b), "sha256": sha256_bytes(b)})
    deliv_meta = []
    for rel in deliverable_files:
        b = (ROOT / rel).read_bytes()
        deliv_meta.append({"path": rel, "bytes": len(b), "sha256": sha256_bytes(b)})
    root_digest = sha256_bytes(
        "\n".join(f"{d['path']}:{d['sha256']}" for d in sorted(deliv_meta, key=lambda x: x["path"])).encode("utf-8")
    )
    manifest = {
        "issue_key": "R03_TIER2_1CO",
        "parent_issue_number": 47,
        "fixed_now": FIXED_NOW,
        "knowledge_as_of": KNOWLEDGE_AS_OF,
        "inputs": inputs_meta,
        "deliverables": deliv_meta,
        "manifest_root_digest": root_digest,
    }
    write_lf_text(OUT_DIR / "manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")

    # 6. review.json (SELF_CHECK)
    review = {
        "issue_key": "R03_TIER2_1CO",
        "parent_issue_number": 47,
        "generated_at": FIXED_NOW,
        "knowledge_as_of": KNOWLEDGE_AS_OF,
        "review_nature": "SELF_CHECK",
        "decision": "SELF_CHECK_PASS_WITH_LIMITS",
        "companies_count": 1,
        "ready_for_r04": 0,
        "held_out": 1,
        "R04_released": False,
        "issue_53_touched": False,
        "issue_53_status": "OPEN",
        "manifest_root_digest": root_digest,
    }
    write_lf_text(OUT_DIR / "review.json", json.dumps(review, ensure_ascii=False, indent=2) + "\n")

    print(f"R03_TIER2_1CO built: 1 company (READY=0, HOLD=1) | root={root_digest[:12]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
