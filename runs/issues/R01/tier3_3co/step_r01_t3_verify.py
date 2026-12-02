#!/usr/bin/env python3
"""Independent verifier for R01 TIER_3 3-company extension (SZ:300503, SZ:301510, SZ:300748)."""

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
    release = json.loads((OUT_DIR / "release_r01_tier3_3co.json").read_text(encoding="utf-8"))
    acc1 = json.loads((ROOT / "runs/issues/R00/tier3_t1/acceptance_r00_t3_t1_20261202.json").read_text(encoding="utf-8"))
    acc2 = json.loads((ROOT / "runs/issues/R00/tier3_t2a/acceptance_r00_t3_t2a_20261202.json").read_text(encoding="utf-8"))
    s08_map = {r["security_id"]: r for r in load_csv(ROOT / "runs/issues/S08/business_verification_candidates.csv")}
    s05_flags: dict[str, dict[str, dict]] = {}
    for row in load_csv(ROOT / "runs/issues/S05/quality_flags.csv"):
        s05_flags.setdefault(row["security_id"], {})[row["metric_id"]] = row

    disp = load_csv(OUT_DIR / "financial_attribution_dispatch.csv")
    scope = load_csv(OUT_DIR / "robot_revenue_scope.csv")
    attr = json.loads((OUT_DIR / "attribution_review.json").read_text(encoding="utf-8"))

    print(f"R01_TIER3_3CO verify @ {manifest.get('fixed_now')} root={ROOT}")

    r00_adv = set(acc1["routing"]["ADVANCE_TO_R01"]) | set(acc2["routing"]["ADVANCE_TO_R01"])
    rel_ids = {c["security_id"] for c in release["companies"]}
    cols_ok = bool(scope) and {"security_id", "fy2025_pure_robot_rev_cny", "anchor_pure_robot_rev_cny"}.issubset(scope[0].keys())
    v01_ok = (
        cols_ok and acc1.get("decision") == "ACCEPTED_WITH_LIMITS" and acc2.get("decision") == "ACCEPTED_WITH_LIMITS"
        and r00_adv == rel_ids == {r.get("security_id") for r in disp} == {r.get("security_id") for r in scope} == {c["security_id"] for c in attr["companies"]}
        and len(disp) == 3
    )
    check("V01", "3 家名单与 R00 TIER_3 独立验收 ADVANCE_TO_R01 100% 一致", v01_ok, f"r00_adv={sorted(r00_adv)}")

    anchor_bad = [c["security_id"] for c in attr["companies"] if c["anchor_period"] != "20260630" or c["anchor_period"] != s08_map[c["security_id"]]["s05_anchor_period"]]
    v02_ok = attr.get("knowledge_as_of") == "2026-10-25" and not anchor_bad
    check("V02", "知识截止日 2026-10-25，3 家全部 H1(20260630) 锚定期一致", v02_ok, f"bad={anchor_bad}")

    bad_pure = [r.get("security_id") for r in scope if r.get("fy2025_pure_robot_rev_cny") != "UNKNOWN" or r.get("anchor_pure_robot_rev_cny") != "UNKNOWN"]
    check("V03", "收入范围防污染：3 家混合分部纯机器人收入全部严格留 UNKNOWN", not bad_pure, f"bad={bad_pure}")

    s05_diffs = []
    for c in attr["companies"]:
        sid = c["security_id"]
        qf = c["financial_metrics_from_s02_s05"]["s05_quality_flags"]
        for mid in ("M04", "M08", "M10", "M11", "M12"):
            ref = s05_flags[sid][mid]
            got = qf.get(mid, {})
            if got.get("metric_value") != ref["metric_value"] or got.get("rh_status") != ref["rh_status"] or got.get("metric_status") != ref["metric_status"]:
                s05_diffs.append(f"{sid}:{mid}")
    check("V04", "S05 五项质量指标(15/15)与冻结表逐格 0 差异一致", not s05_diffs, f"diffs={s05_diffs}")

    li_bad = []
    for c in attr["companies"]:
        li = c["leading_indicators_check"]
        for k in ("contract_liabilities", "backlog_orders", "cip_robot_capacity"):
            if not str(li.get(k, "")).strip():
                li_bad.append(f"{c['security_id']}:{k}")
    check("V05", "先行指标（合同负债/在手订单/在建工程）完备落地", not li_bad, f"li_bad={li_bad}")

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
    check("V06", "manifest 输入/交付 SHA-256 与根摘要精确匹配，全部纯 LF 无 BOM",
          not in_bad and not deliv_bad and not crlf_bad and not bom_bad and root_ok,
          f"in_bad={in_bad} deliv_bad={deliv_bad} root_ok={root_ok}")

    v07_ok = review.get("review_nature") == "SELF_CHECK" and review.get("R03_released") is False and review.get("R04_started") is False and review.get("issue_53_touched") is False and review.get("issue_53_status") == "OPEN"
    check("V07", "放行边界：SELF_CHECK 不冒充独立验收，不放行 R03/R04，不触碰 #53", v07_ok, f"nature={review.get('review_nature')}")

    env = os.environ.copy()
    env["R01_T3_FIXED_NOW"] = manifest["fixed_now"]
    before = {d["path"]: (ROOT / d["path"]).read_bytes() for d in manifest["deliverables"]}
    before["runs/issues/R01/tier3_3co/manifest.json"] = (OUT_DIR / "manifest.json").read_bytes()
    before["runs/issues/R01/tier3_3co/review.json"] = (OUT_DIR / "review.json").read_bytes()
    proc = subprocess.run([sys.executable, str(OUT_DIR / "step_r01_t3_build.py")], env=env, capture_output=True, text=True)
    after_diffs = [k for k, v in before.items() if (ROOT / k).read_bytes() != v]
    check("V08", "固定时间戳重跑构建逐字节一致", proc.returncode == 0 and not after_diffs, f"rc={proc.returncode} diffs={after_diffs}")

    derived = "SELF_CHECK_PASS_WITH_LIMITS" if not anomalies else "NOT_ACCEPTED_PENDING_FIX"
    check("V09", "review.json 结论与独立重算异常清单动态一致", review.get("decision") == derived, f"review={review.get('decision')} derived={derived}")

    passed = sum(1 for r in results if r[2])
    print(f"checks {passed}/{len(results)} PASS, anomalies={len(anomalies)}")
    return 0 if not anomalies else 1


if __name__ == "__main__":
    sys.exit(main())
