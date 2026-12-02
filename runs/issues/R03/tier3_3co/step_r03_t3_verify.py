#!/usr/bin/env python3
"""Independent verifier for R03 TIER_3 3-company extension (SZ:300503, SZ:301510, SZ:300748)."""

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
    r01_acc = json.loads((ROOT / "runs/issues/R01/tier3_3co/acceptance_r01_t3_20261202.json").read_text(encoding="utf-8"))
    r02_acc = json.loads((ROOT / "runs/issues/R02/acceptance_r02_20261126.json").read_text(encoding="utf-8"))
    disp = load_csv(OUT_DIR / "inflection_batch_dispatch.csv")
    cases = load_csv(OUT_DIR / "inflection_cases.csv")

    print(f"R03_TIER3_3CO verify @ {manifest.get('fixed_now')} root={ROOT}")

    req_cols = {"security_id", "anchor_period", "knowledge_as_of", "product_line_separation", "alternative_explanations", "falsifiers", "evidence_gaps", "r04_valuation_readiness", "r04_scenario_constraints"}
    cols_ok = bool(cases) and req_cols.issubset(cases[0].keys())
    want = set(r01_acc["routing"]["R03_PRIORITY_A"])
    v01_ok = cols_ok and r01_acc.get("decision") == "ACCEPTED_WITH_LIMITS" and r02_acc.get("decision") == "ACCEPTED_WITH_LIMITS" and {r.get("security_id") for r in disp} == want == {r.get("security_id") for r in cases} and len(cases) == 3
    check("V01", "3 家名单与 R01_TIER3_3CO 独立验收 R03_PRIORITY_A 100% 一致", v01_ok, f"cols_ok={cols_ok} want={sorted(want)}")

    v02_ok = all(r.get("anchor_period") == "20260630" and r.get("knowledge_as_of") == "2026-10-25" and r.get("r02_topic_id") == "R02_T01" for r in cases)
    check("V02", "3 家全部 H1(20260630) 锚定、知识截止日 2026-10-25、R02_T01 对照一致", v02_ok, "anchor/topic mismatch")

    c_by_id = {r.get("security_id"): r for r in cases}
    v03_ok = (
        all("UNKNOWN" in r.get("product_line_separation", "") and "F1：" in r.get("falsifiers", "") and "G1：" in r.get("evidence_gaps", "") for r in cases)
        and "RH04" in c_by_id.get("SZ:300503", {}).get("r04_scenario_constraints", "")
        and "RH04" in c_by_id.get("SZ:301510", {}).get("r04_scenario_constraints", "")
        and "5.61%" in c_by_id.get("SZ:300748", {}).get("r04_scenario_constraints", "")
    )
    check("V03", "产品线分离、反方解释、可推翻信号与 RH04/占比约束完整落地", v03_ok, "missing constraints")

    ready = sum(1 for r in cases if r.get("r04_valuation_readiness") == "READY_FOR_SCENARIO_VALUATION_WITH_LIMITS")
    hold = sum(1 for r in cases if r.get("r04_valuation_readiness") == "HOLD_UNTIL_QUALITY_OR_SCOPE_CLARIFIED")
    check("V04", f"R04 准入判定(READY={ready}, HOLD={hold})与 review.json 一致", ready == review.get("ready_for_r04") == 3 and hold == review.get("held_out") == 0, f"ready={ready} hold={hold}")

    in_bad, deliv_bad, crlf_bad, bom_bad = [], [], [], []
    for item in manifest["inputs"]:
        p = ROOT / item["path"]
        if not p.exists() or len(read_lf_bytes(p)) != item["bytes"] or sha256_bytes(read_lf_bytes(p)) != item["sha256"]:
            in_bad.append(item["path"])
    for item in manifest["deliverables"]:
        p = ROOT / item["path"]
        if not p.exists():
            deliv_bad.append(item["path"])
        else:
            b = p.read_bytes()
            if b"\r\n" in b: crlf_bad.append(item["path"])
            if b.startswith(b"\xef\xbb\xbf"): bom_bad.append(item["path"])
            if len(b) != item["bytes"] or sha256_bytes(b) != item["sha256"]: deliv_bad.append(item["path"])
    root_ok = sha256_bytes("\n".join(f"{d['path']}:{d['sha256']}" for d in sorted(manifest["deliverables"], key=lambda x: x["path"])).encode("utf-8")) == manifest["manifest_root_digest"] == review.get("manifest_root_digest")
    check("V05", "manifest 输入/交付 SHA-256 与根摘要精确匹配，全部纯 LF 无 BOM",
          not in_bad and not deliv_bad and not crlf_bad and not bom_bad and root_ok, f"in_bad={in_bad} deliv_bad={deliv_bad} root_ok={root_ok}")

    v06_ok = review.get("review_nature") == "SELF_CHECK" and review.get("R04_released") is False and review.get("issue_53_touched") is False and review.get("issue_53_status") == "OPEN"
    check("V06", "放行边界：SELF_CHECK 不冒充独立验收，不放行 R04，不触碰 #53", v06_ok, f"nature={review.get('review_nature')}")

    env = os.environ.copy()
    env["R03_T3_FIXED_NOW"] = manifest["fixed_now"]
    before = {d["path"]: (ROOT / d["path"]).read_bytes() for d in manifest["deliverables"]}
    before["runs/issues/R03/tier3_3co/manifest.json"] = (OUT_DIR / "manifest.json").read_bytes()
    before["runs/issues/R03/tier3_3co/review.json"] = (OUT_DIR / "review.json").read_bytes()
    proc = subprocess.run([sys.executable, str(OUT_DIR / "step_r03_t3_build.py")], env=env, capture_output=True, text=True)
    after_diffs = [k for k, v in before.items() if (ROOT / k).read_bytes() != v]
    check("V07", "固定时间戳重跑构建逐字节一致", proc.returncode == 0 and not after_diffs, f"rc={proc.returncode} diffs={after_diffs}")

    derived = "SELF_CHECK_PASS_WITH_LIMITS" if not anomalies else "NOT_ACCEPTED_PENDING_FIX"
    check("V08", "review.json 结论与独立重算异常清单动态一致", review.get("decision") == derived, f"review={review.get('decision')} derived={derived}")

    passed = sum(1 for r in results if r[2])
    print(f"checks {passed}/{len(results)} PASS, anomalies={len(anomalies)}")
    return 0 if not anomalies else 1


if __name__ == "__main__":
    sys.exit(main())
