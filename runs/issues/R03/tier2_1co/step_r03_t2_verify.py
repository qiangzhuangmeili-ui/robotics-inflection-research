#!/usr/bin/env python3
"""Independent verifier for R03 TIER_2 1-company extension (SZ:002997 瑞鹄模具)."""

from __future__ import annotations

import csv
import hashlib
import json
import os
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[4]
OUT_DIR = pathlib.Path(__file__).resolve().parent


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def read_lf_bytes(p: pathlib.Path) -> bytes:
    return p.read_bytes().replace(b"\r\n", b"\n")


def load_csv(p: pathlib.Path) -> list[dict]:
    with p.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def main() -> int:
    anomalies: list[str] = []
    results: list[tuple[str, str, bool, str]] = []

    def check(vid: str, name: str, ok: bool, detail: str) -> None:
        results.append((vid, name, ok, detail))
        print(f"  [{'PASS' if ok else 'FAIL'}] {vid} {name}")
        if not ok:
            print(f"         {detail}")
            anomalies.append(f"{vid}: {detail}")

    manifest = json.loads((OUT_DIR / "manifest.json").read_text(encoding="utf-8"))
    review = json.loads((OUT_DIR / "review.json").read_text(encoding="utf-8"))
    r01_acc = json.loads((ROOT / "runs/issues/R01/tier2_3co/acceptance_r01_t2_20261202.json").read_text(encoding="utf-8"))
    r02_acc = json.loads((ROOT / "runs/issues/R02/acceptance_r02_20261126.json").read_text(encoding="utf-8"))
    r01_attr = json.loads((ROOT / "runs/issues/R01/tier2_3co/attribution_review.json").read_text(encoding="utf-8"))

    disp = load_csv(OUT_DIR / "inflection_batch_dispatch.csv")
    cases = load_csv(OUT_DIR / "inflection_cases.csv")

    print(f"R03_TIER2_1CO verify @ {manifest.get('fixed_now')} root={ROOT}")

    # V01: Exact 1 company matching R01_TIER2_3CO R03_PRIORITY_A & upstream acceptances
    r01_pa = [c["security_id"] for c in r01_attr["companies"] if c["r03_priority_bucket"] == "R03_PRIORITY_A"]
    req_case_cols = {
        "security_id", "stock_name", "anchor_period", "r02_topic_id", "knowledge_as_of",
        "product_line_separation", "two_period_comparable_facts", "alternative_explanations",
        "falsifiers", "evidence_gaps", "inflection_verdict", "r04_valuation_readiness",
    }
    cols_ok = bool(cases) and req_case_cols.issubset(cases[0].keys()) and bool(disp) and "security_id" in disp[0]
    v01_ok = (
        cols_ok
        and r01_acc.get("decision") == "ACCEPTED_WITH_LIMITS"
        and r02_acc.get("decision") == "ACCEPTED_WITH_LIMITS"
        and r01_pa == ["SZ:002997"]
        and [r.get("security_id") for r in disp] == ["SZ:002997"]
        and [r.get("security_id") for r in cases] == ["SZ:002997"]
    )
    check("V01", "名单与 R01_TIER2_3CO 独立验收 R03_PRIORITY_A（瑞鹄模具）100% 一致", v01_ok, f"cols_ok={cols_ok} r01_pa={r01_pa}")

    # V02: 9M anchor & knowledge_as_of
    c0 = cases[0] if cases else {}
    v02_ok = c0.get("anchor_period") == "20260930" and c0.get("knowledge_as_of") == "2026-10-25" and c0.get("r02_topic_id") == "R02_T02"
    check("V02", "9M 独立锚定(20260930)、知识截止日 2026-10-25、R02_T02 对照一致", v02_ok,
          f"anc={c0.get('anchor_period')} asof={c0.get('knowledge_as_of')} topic={c0.get('r02_topic_id')}")

    # V03: Anti-pollution & counter-evidence completeness
    v03_ok = (
        "UNKNOWN" in c0.get("product_line_separation", "")
        and "未产生重大影响" in c0.get("product_line_separation", "")
        and "2026-09-17" in c0.get("product_line_separation", "")
        and "F1：" in c0.get("falsifiers", "") and "F2：" in c0.get("falsifiers", "")
        and "G1：" in c0.get("evidence_gaps", "")
        and "-20.94%" in c0.get("two_period_comparable_facts", "")
        and "50.49%" in c0.get("alternative_explanations", "")
        and "48.13%" in c0.get("alternative_explanations", "")
    )
    check("V03", "产品线分离、2026-09-17披露、反方解释、可推翻信号与证据缺口完整落地", v03_ok, "missing required counter-evidence elements")

    # V04: HOLD routing consistency
    ready_cnt = sum(1 for r in cases if r.get("r04_valuation_readiness") == "READY_FOR_SCENARIO_VALUATION_WITH_LIMITS")
    hold_cnt = sum(1 for r in cases if r.get("r04_valuation_readiness") == "HOLD_UNTIL_QUALITY_OR_SCOPE_CLARIFIED")
    v04_ok = (
        ready_cnt == 0 and hold_cnt == 1
        and review["ready_for_r04"] == ready_cnt
        and review["held_out"] == hold_cnt
        and review["R04_released"] is False
    )
    check("V04", "R04 准入判定(HOLD=1, READY=0)与 review.json 及放行锁一致", v04_ok, f"ready={ready_cnt} hold={hold_cnt}")

    # V05: Manifest SHA-256, root digest, pure LF, no BOM
    in_bad, deliv_bad, crlf_bad, bom_bad = [], [], [], []
    for item in manifest["inputs"]:
        p = ROOT / item["path"]
        if not p.exists():
            in_bad.append(item["path"])
        else:
            b = read_lf_bytes(p)
            if len(b) != item["bytes"] or sha256_bytes(b) != item["sha256"]:
                in_bad.append(item["path"])
    for item in manifest["deliverables"]:
        p = ROOT / item["path"]
        if not p.exists():
            deliv_bad.append(item["path"])
        else:
            b = p.read_bytes()
            if b"\r\n" in b:
                crlf_bad.append(item["path"])
            if b.startswith(b"\xef\xbb\xbf"):
                bom_bad.append(item["path"])
            if len(b) != item["bytes"] or sha256_bytes(b) != item["sha256"]:
                deliv_bad.append(item["path"])
    recomputed_root = sha256_bytes(
        "\n".join(f"{d['path']}:{d['sha256']}" for d in sorted(manifest["deliverables"], key=lambda x: x["path"])).encode("utf-8")
    )
    root_ok = recomputed_root == manifest["manifest_root_digest"] == review.get("manifest_root_digest")
    check("V05", "manifest 输入/交付 SHA-256 与根摘要精确匹配，全部纯 LF 无 BOM",
          not in_bad and not deliv_bad and not crlf_bad and not bom_bad and root_ok,
          f"in_bad={in_bad} deliv_bad={deliv_bad} root_ok={root_ok} crlf={crlf_bad} bom={bom_bad}")

    # V06: Guardrails
    v06_ok = (
        review.get("review_nature") == "SELF_CHECK"
        and review.get("issue_53_touched") is False
        and review.get("issue_53_status") == "OPEN"
    )
    check("V06", "放行边界：SELF_CHECK 不冒充独立验收，不触碰 #53", v06_ok, f"nature={review.get('review_nature')}")

    # V07: Fixed-timestamp byte-identical rebuild
    env = os.environ.copy()
    env["R03_T2_FIXED_NOW"] = manifest["fixed_now"]
    before = {d["path"]: (ROOT / d["path"]).read_bytes() for d in manifest["deliverables"]}
    before["runs/issues/R03/tier2_1co/manifest.json"] = (OUT_DIR / "manifest.json").read_bytes()
    before["runs/issues/R03/tier2_1co/review.json"] = (OUT_DIR / "review.json").read_bytes()
    proc = subprocess.run([sys.executable, str(OUT_DIR / "step_r03_t2_build.py")], env=env, capture_output=True, text=True)
    after_diffs = [k for k, v in before.items() if (ROOT / k).read_bytes() != v]
    check("V07", "固定时间戳重跑构建逐字节一致", proc.returncode == 0 and len(after_diffs) == 0, f"rc={proc.returncode} diffs={after_diffs}")

    # V08: Dynamic decision consistency
    derived = "SELF_CHECK_PASS_WITH_LIMITS" if len(anomalies) == 0 else "NOT_ACCEPTED_PENDING_FIX"
    check("V08", "review.json 结论与独立重算异常清单动态一致", review.get("decision") == derived,
          f"review={review.get('decision')} derived={derived}")

    passed = sum(1 for r in results if r[2])
    print(f"checks {passed}/{len(results)} PASS, anomalies={len(anomalies)}")
    return 0 if len(anomalies) == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
