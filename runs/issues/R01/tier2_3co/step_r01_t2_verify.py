#!/usr/bin/env python3
"""Independent verifier for R01 TIER_2 3-company extension (SZ:300853, SZ:300161, SZ:002997)."""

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


def read_lf_bytes(path: pathlib.Path) -> bytes:
    return path.read_bytes().replace(b"\r\n", b"\n")


def load_csv(path: pathlib.Path) -> list[dict]:
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def main() -> int:
    anomalies: list[str] = []
    results: list[tuple[str, str, bool, str]] = []

    def check(vid: str, name: str, ok: bool, detail: str) -> None:
        results.append((vid, name, ok, detail))
        status = "PASS" if ok else "FAIL"
        print(f"  [{status}] {vid} {name}")
        if not ok:
            print(f"         {detail}")
            anomalies.append(f"{vid}: {detail}")

    manifest = json.loads((OUT_DIR / "manifest.json").read_text(encoding="utf-8"))
    review = json.loads((OUT_DIR / "review.json").read_text(encoding="utf-8"))
    release = json.loads((OUT_DIR / "release_r01_tier2_3co.json").read_text(encoding="utf-8"))
    r00_acc = json.loads((ROOT / "runs/issues/R00/tier2/acceptance_r00_tier2_20261130.json").read_text(encoding="utf-8"))
    r00_reg = {r["security_id"]: r for r in load_csv(ROOT / "runs/issues/R00/tier2/tier2_register.csv")}
    s08_map = {r["security_id"]: r for r in load_csv(ROOT / "runs/issues/S08/business_verification_candidates.csv")}
    s05_flags: dict[str, dict[str, dict]] = {}
    for row in load_csv(ROOT / "runs/issues/S05/quality_flags.csv"):
        s05_flags.setdefault(row["security_id"], {})[row["metric_id"]] = row

    disp = load_csv(OUT_DIR / "financial_attribution_dispatch.csv")
    scope = load_csv(OUT_DIR / "robot_revenue_scope.csv")
    attr = json.loads((OUT_DIR / "attribution_review.json").read_text(encoding="utf-8"))

    print(f"R01_TIER2_3CO verify @ {manifest.get('fixed_now')} root={ROOT}")

    # V01: Exact 3 companies matching R00 TIER_2 accepted ADVANCE_TO_R01 list
    r00_adv = {sid for sid, r in r00_reg.items() if r.get("routing_recommendation") == "ADVANCE_TO_R01"}
    rel_ids = {c["security_id"] for c in release["companies"]}
    disp_ids = [r["security_id"] for r in disp]
    scope_ids = [r["security_id"] for r in scope]
    attr_ids = [c["security_id"] for c in attr["companies"]]
    v01_ok = (
        len(r00_adv) == 3
        and r00_adv == rel_ids == set(disp_ids) == set(scope_ids) == set(attr_ids)
        and len(disp_ids) == 3
        and r00_acc.get("decision") == "ACCEPTED_WITH_LIMITS"
    )
    check("V01", "3 家名单与 R00 TIER_2 独立验收 ADVANCE_TO_R01 100% 一致", v01_ok,
          f"r00_adv={sorted(r00_adv)} disp={disp_ids} acc={r00_acc.get('decision')}")

    # V02: Knowledge cutoff & H1(2) vs 9M(1) strict anchor separation
    h1_ids = {c["security_id"] for c in attr["companies"] if c["anchor_period"] == "20260630"}
    m9_ids = {c["security_id"] for c in attr["companies"] if c["anchor_period"] == "20260930"}
    anchor_mismatch = [
        c["security_id"] for c in attr["companies"]
        if c["anchor_period"] != s08_map[c["security_id"]]["s05_anchor_period"]
        or c["anchor_period"] != r00_reg[c["security_id"]]["anchor_period"]
    ]
    v02_ok = (
        attr.get("knowledge_as_of") == "2026-10-25"
        and h1_ids == {"SZ:300853", "SZ:300161"}
        and m9_ids == {"SZ:002997"}
        and len(anchor_mismatch) == 0
        and all(r["knowledge_as_of"] == "2026-10-25" for r in scope)
    )
    check("V02", "知识截止日 2026-10-25，2 家 H1 与 1 家 9M 锚定期严格分离", v02_ok,
          f"h1={sorted(h1_ids)} m9={sorted(m9_ids)} mismatch={anchor_mismatch}")

    # V03: Pure robot revenue anti-pollution
    scope_by_id = {r["security_id"]: r for r in scope}
    v03_ok = (
        scope_by_id["SZ:300853"]["fy2025_pure_robot_rev_cny"] == "45314215.75"
        and scope_by_id["SZ:300853"]["anchor_pure_robot_rev_cny"] == "19391968.45"
        and scope_by_id["SZ:300161"]["fy2025_pure_robot_rev_cny"] == "286931329.48"
        and scope_by_id["SZ:300161"]["anchor_pure_robot_rev_cny"] == "UNKNOWN"
        and scope_by_id["SZ:002997"]["fy2025_pure_robot_rev_cny"] == "UNKNOWN"
        and scope_by_id["SZ:002997"]["anchor_pure_robot_rev_cny"] == "UNKNOWN"
    )
    check("V03", "收入范围防污染：仅单列项填值，混合分部纯机器人严格留 UNKNOWN", v03_ok,
          f"300853=({scope_by_id['SZ:300853']['fy2025_pure_robot_rev_cny']},{scope_by_id['SZ:300853']['anchor_pure_robot_rev_cny']}) "
          f"300161=({scope_by_id['SZ:300161']['fy2025_pure_robot_rev_cny']},{scope_by_id['SZ:300161']['anchor_pure_robot_rev_cny']}) "
          f"002997=({scope_by_id['SZ:002997']['fy2025_pure_robot_rev_cny']},{scope_by_id['SZ:002997']['anchor_pure_robot_rev_cny']})")

    # V04: Exact S05 quality_flags 15/15 reconciliation
    s05_diffs = []
    for c in attr["companies"]:
        sid = c["security_id"]
        qf = c["financial_metrics_from_s02_s05"]["s05_quality_flags"]
        for mid in ("M04", "M08", "M10", "M11", "M12"):
            ref = s05_flags[sid][mid]
            got = qf.get(mid, {})
            if (
                got.get("metric_value") != ref["metric_value"]
                or got.get("rh_status") != ref["rh_status"]
                or got.get("metric_status") != ref["metric_status"]
            ):
                s05_diffs.append(f"{sid}:{mid}")
    check("V04", "S05 五项质量指标(15/15)与冻结表逐格 0 差异一致", len(s05_diffs) == 0, f"diffs={s05_diffs}")

    # V05: Leading indicators & non-consolidated exclusions
    li_bad = []
    for c in attr["companies"]:
        sid = c["security_id"]
        li = c["leading_indicators_check"]
        for k in ("contract_liabilities", "backlog_orders", "cip_robot_capacity"):
            if not str(li.get(k, "")).strip():
                li_bad.append(f"{sid}:{k}")
        cl = str(li.get("contract_liabilities", ""))
        if not (cl.startswith("UNKNOWN") or ("合同负债" in cl and any(ch.isdigit() for ch in cl))):
            li_bad.append(f"{sid}:contract_liabilities_ungrounded")
    excl_ok = ("成飞" in scope_by_id["SZ:002997"]["non_consolidated_excluded"]) and ("佛山华数" in scope_by_id["SZ:300161"]["consolidation_boundary_note"])
    check("V05", "先行指标完备（含合同负债实数）且并表/参股边界显式声明", len(li_bad) == 0 and excl_ok,
          f"li_bad={li_bad} excl_ok={excl_ok}")

    # V06: Routing counts match actual company rows
    cnt_a = sum(1 for c in attr["companies"] if c["r03_priority_bucket"] == "R03_PRIORITY_A")
    cnt_obs = sum(1 for c in attr["companies"] if c["r03_priority_bucket"] == "R03_OBSERVE_OR_DEFER")
    v06_ok = (
        attr["routing_summary"]["R03_PRIORITY_A"] == cnt_a == review["r03_priority_a"]
        and attr["routing_summary"]["R03_OBSERVE_OR_DEFER"] == cnt_obs == review["r03_observe_or_defer"]
        and cnt_a + cnt_obs == 3
    )
    check("V06", "R03 分流计数与明细行逐项一致", v06_ok, f"a={cnt_a} obs={cnt_obs}")

    # V07: Manifest SHA-256, root digest, pure LF, no BOM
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
    check("V07", "manifest 输入/交付 SHA-256 与根摘要精确匹配，全部纯 LF 无 BOM",
          not in_bad and not deliv_bad and not crlf_bad and not bom_bad and root_ok,
          f"in_bad={in_bad} deliv_bad={deliv_bad} root_ok={root_ok} crlf={crlf_bad} bom={bom_bad}")

    # V08: Release guardrails
    v08_ok = (
        review.get("review_nature") == "SELF_CHECK"
        and review.get("R03_released") is False
        and review.get("R04_started") is False
        and review.get("issue_53_touched") is False
        and review.get("issue_53_status") == "OPEN"
    )
    check("V08", "放行边界：SELF_CHECK 不冒充独立验收，不触碰 #53", v08_ok,
          f"review_nature={review.get('review_nature')} i53={review.get('issue_53_status')}")

    # V09: Fixed-timestamp byte-identical rebuild
    env = os.environ.copy()
    env["R01_T2_FIXED_NOW"] = manifest["fixed_now"]
    before = {d["path"]: (ROOT / d["path"]).read_bytes() for d in manifest["deliverables"]}
    before["runs/issues/R01/tier2_3co/manifest.json"] = (OUT_DIR / "manifest.json").read_bytes()
    before["runs/issues/R01/tier2_3co/review.json"] = (OUT_DIR / "review.json").read_bytes()
    proc = subprocess.run([sys.executable, str(OUT_DIR / "step_r01_t2_build.py")], env=env, capture_output=True, text=True)
    after_diffs = [k for k, v in before.items() if (ROOT / k).read_bytes() != v]
    v09_ok = proc.returncode == 0 and len(after_diffs) == 0
    check("V09", "固定时间戳重跑构建逐字节一致", v09_ok, f"rc={proc.returncode} diffs={after_diffs}")

    # V10: Dynamic decision consistency
    derived = "SELF_CHECK_PASS_WITH_LIMITS" if len(anomalies) == 0 else "NOT_ACCEPTED_PENDING_FIX"
    v10_ok = review.get("decision") == derived
    check("V10", "review.json 结论与独立重算异常清单动态一致", v10_ok, f"review={review.get('decision')} derived={derived}")

    passed = sum(1 for r in results if r[2])
    print(f"checks {passed}/{len(results)} PASS, anomalies={len(anomalies)}")
    return 0 if len(anomalies) == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
