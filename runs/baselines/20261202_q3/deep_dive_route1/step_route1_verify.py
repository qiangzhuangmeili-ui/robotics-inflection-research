#!/usr/bin/env python3
"""Independent verifier for the 2026-12-02 Route-1 deep-dive deliverables."""

from __future__ import annotations

import csv
import hashlib
import json
import os
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[4]
BASE_DIR = pathlib.Path(__file__).resolve().parents[1]
OUT_DIR = pathlib.Path(__file__).resolve().parent

EXPECTED_TARGETS = {"BJ:920593", "SZ:300503", "SZ:301510", "SZ:002472"}
KEY_NOTICE_SIGNATURES = {
    ("BJ:920593", "2026-11-25", "1225689210"),
    ("BJ:920593", "2026-11-04", "1225658351"),
    ("BJ:920593", "2026-08-28", "1225532638"),
    ("BJ:920593", "2026-01-09", "1224927816"),
    ("BJ:920593", "2025-09-12", "1224657784"),
    ("BJ:920593", "2025-04-29", "1223420288"),
    ("SZ:002472", "2026-09-04", "1225547331"),
    ("SZ:002472", "2026-09-22", "1225574870"),
}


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
    inv = load_csv(OUT_DIR / "notice_inventory.csv")
    dz = load_csv(OUT_DIR / "dingzhi_governance_timeline_920593.csv")
    ar = load_csv(OUT_DIR / "ar_quality_comparison_300503_301510.csv")
    hd = load_csv(OUT_DIR / "huandong_spinoff_and_reducer_segment_002472.csv")
    findings = load_csv(OUT_DIR / "route1_findings.csv")
    base_fin = {r["security_id"]: r for r in load_csv(BASE_DIR / "q3_financials_14co.csv")}

    print(f"ROUTE1_20261202 verify @ {manifest.get('fixed_now')} root={ROOT}")

    # V01: File presence, 4-company findings coverage, key cited notices VERIFIED_PDF
    verified_sigs = set()
    for r in inv:
        if r.get("verify_status") == "VERIFIED_PDF":
            for _, dt_str, nid in KEY_NOTICE_SIGNATURES:
                if r["security_id"] == _ and r["disclosure_date"] == dt_str and nid in r["local_path"]:
                    verified_sigs.add((_, dt_str, nid))
    v01_ok = (
        len(findings) == 4
        and {r["security_id"] for r in findings} == EXPECTED_TARGETS
        and len(dz) == 9
        and len(ar) == 10
        and len(hd) == 6
        and verified_sigs == KEY_NOTICE_SIGNATURES
        and (OUT_DIR / "ROUTE1_REPORT.md").exists()
    )
    check(
        "V01",
        "4 家标的路径全覆盖，时间线/应收/环动表格与关键引用公告 VERIFIED_PDF 完备",
        v01_ok,
        f"findings={len(findings)} dz={len(dz)} ar={len(ar)} hd={len(hd)} sigs={len(verified_sigs)}/{len(KEY_NOTICE_SIGNATURES)}",
    )

    # V02: Independent arithmetic recomputation & cross-check against accepted 9M/Q3 baseline
    arith_bad = []
    ar_by_key = {(r["security_id"], r["period"]): r for r in ar}
    for r in ar:
        sid = r["security_id"]
        per = r["period"]
        rev = float(r["revenue_cny"])
        cash = float(r["cash_received_sales_cny"])
        if abs(float(r["cash_to_rev_pct"]) - round(cash / rev * 100.0, 2)) > 0.02:
            arith_bad.append(f"{sid}:{per}:cash_to_rev")
        if r["net_profit_attr_cny"] not in ("NOT_EXTRACTED_IN_R1", "UNKNOWN"):
            np_v = float(r["net_profit_attr_cny"])
            ocf_v = float(r["ocf_cny"])
            if abs(float(r["m08_ocf_to_np"]) - round(ocf_v / np_v, 4)) > 0.0002:
                arith_bad.append(f"{sid}:{per}:m08")
        if r["ar_gross_cny"] not in ("UNKNOWN", "NOT_EXTRACTED_IN_R1"):
            gross = float(r["ar_gross_cny"])
            bad = float(r["ar_bad_debt_cny"])
            net = float(r["ar_net_cny"])
            if abs((gross - bad) - net) > 0.02:
                arith_bad.append(f"{sid}:{per}:ar_net")
            aging_sum = (
                float(r["ar_aging_le1y_cny"])
                + float(r["ar_aging_1_2y_cny"])
                + float(r["ar_aging_2_3y_cny"])
                + float(r["ar_aging_gt3y_cny"])
            )
            if abs(aging_sum - gross) > 0.05:
                arith_bad.append(f"{sid}:{per}:aging_sum({aging_sum}!={gross})")

    for sid in ("SZ:300503", "SZ:301510"):
        r_h1 = ar_by_key[(sid, "H1_2026")]
        r_9m = ar_by_key[(sid, "9M_2026")]
        r_q3 = ar_by_key[(sid, "Q3_2026_STANDALONE")]
        for fld in ("revenue_cny", "cash_received_sales_cny", "net_profit_attr_cny", "ocf_cny"):
            diff = round(float(r_9m[fld]) - float(r_h1[fld]), 2)
            if abs(diff - float(r_q3[fld])) > 0.02:
                arith_bad.append(f"{sid}:Q3_{fld}")
        if abs(float(r_9m["revenue_cny"]) - float(base_fin[sid]["rev_9m_cny"])) > 0.02:
            arith_bad.append(f"{sid}:9m_rev_vs_base")
        if abs(float(r_9m["net_profit_attr_cny"]) - float(base_fin[sid]["np_9m_cny"])) > 0.02:
            arith_bad.append(f"{sid}:9m_np_vs_base")
        if abs(float(r_9m["ocf_cny"]) - float(base_fin[sid]["ocf_9m_cny"])) > 0.02:
            arith_bad.append(f"{sid}:9m_ocf_vs_base")
        if abs(float(r_9m["ar_net_cny"]) - float(base_fin[sid]["ar_end_cny"])) > 0.02:
            arith_bad.append(f"{sid}:9m_ar_vs_base")

    for r in hd:
        if r["revenue_cny"] != "UNKNOWN" and r["cost_cny"] != "UNKNOWN":
            hr = float(r["revenue_cny"])
            hc = float(r["cost_cny"])
            if abs(float(r["gross_margin_pct"]) - round((hr - hc) / hr * 100.0, 2)) > 0.02:
                arith_bad.append(f"002472:{r['period']}:gm")

    check("V02", "收现比/M08/Q3衍生/账龄加和/毛利率及与14家基线口径 100% 一致可复算", not arith_bad, f"arith_bad={arith_bad}")

    # V03: UNKNOWN discipline & FACT_PLUS_RESEARCH_JUDGMENT
    rep_txt = (OUT_DIR / "ROUTE1_REPORT.md").read_text(encoding="utf-8")
    v03_ok = (
        all(r["huandong_standalone_np_cny"] == "UNKNOWN" for r in hd)
        and all(
            r["combo_le1y_reserve_rate_pct"] == "UNKNOWN"
            for r in ar
            if r["period"] in ("9M_2026", "Q3_2026_STANDALONE")
        )
        and all(r["record_nature"] == "FACT_PLUS_RESEARCH_JUDGMENT" for r in findings)
        and "UNKNOWN" in rep_txt
        and "立案告知书" in rep_txt
        and "信用政策变化" in rep_txt
    )
    check("V03", "未知字段严格记 UNKNOWN（环动单体/证监会处罚结论），事实与研究判断清晰区分", v03_ok, "check failed")

    # V04: Compliance check
    forbidden = ["强烈推荐", "买入评级", "卖出评级", "目标价为", "目标价：", "保证收益", "自动下单"]
    hits = [w for w in forbidden if w in rep_txt or any(w in str(r.values()) for r in findings)]
    check("V04", "无目标价预测、买卖建议或收益承诺", not hits, f"hits={hits}")

    # V05: Manifest SHA-256, root digest, pure LF, no BOM
    in_bad, deliv_bad, crlf_bad, bom_bad = [], [], [], []
    for item in manifest["inputs"]:
        p = ROOT / item["path"]
        if not p.exists():
            in_bad.append(item["path"])
            continue
        raw = p.read_bytes()
        if b"\r\n" in raw:
            crlf_bad.append(item["path"])
        if raw.startswith(b"\xef\xbb\xbf"):
            bom_bad.append(item["path"])
        if len(raw) != item["bytes"] or sha256_bytes(raw) != item["sha256"]:
            in_bad.append(item["path"])
    for item in manifest["deliverables"]:
        b = (ROOT / item["path"]).read_bytes()
        if b"\r\n" in b:
            crlf_bad.append(item["path"])
        if b.startswith(b"\xef\xbb\xbf"):
            bom_bad.append(item["path"])
        if len(b) != item["bytes"] or sha256_bytes(b) != item["sha256"]:
            deliv_bad.append(item["path"])
    root_ok = (
        sha256_bytes(
            "\n".join(
                f"{d['path']}:{d['sha256']}"
                for d in sorted(manifest["deliverables"], key=lambda x: x["path"])
            ).encode("utf-8")
        )
        == manifest["manifest_root_digest"]
    )
    check(
        "V05",
        "manifest 输入/交付 SHA-256 与根摘要精确匹配，全部纯 LF 无 BOM",
        not in_bad and not deliv_bad and not crlf_bad and not bom_bad and root_ok,
        f"in_bad={in_bad} deliv_bad={deliv_bad} crlf={crlf_bad} bom={bom_bad} root_ok={root_ok}",
    )

    # V06: Guardrails (#53 OPEN untouched, R04 old baseline & accepted parent baseline untouched)
    diff_proc = subprocess.run(
        [
            "git",
            "-C",
            str(ROOT),
            "status",
            "--porcelain",
            "--",
            "runs/issues/R04",
            "data/active_issue.json",
            "PROJECT_STATE.json",
            "runs/baselines/20261202_q3/REPORT.md",
            "runs/baselines/20261202_q3/manifest.json",
            "runs/baselines/20261202_q3/acceptance_20261202_q3.json",
        ],
        capture_output=True,
        text=True,
    )
    old_dirty = [ln for ln in diff_proc.stdout.splitlines() if ln.strip() and not ln.startswith("??")]
    check(
        "V06",
        "旧固定基线 runs/issues/R04、已验收父基线及控制文件零修改，#53 OPEN 未触碰，SELF_CHECK 边界明晰",
        review.get("review_nature") == "SELF_CHECK"
        and review.get("issue_53_touched") is False
        and review.get("issue_53_status") == "OPEN"
        and review.get("old_baseline_untouched") is True
        and review.get("parent_baseline_accepted_untouched") is True
        and review.get("manifest_root_digest") == manifest.get("manifest_root_digest")
        and not old_dirty,
        f"old_dirty={old_dirty} review={review.get('review_nature')}",
    )

    # V07: Fixed-timestamp byte-identical rebuild
    env = os.environ.copy()
    env["ROUTE1_FIXED_NOW"] = manifest["fixed_now"]
    before = {d["path"]: (ROOT / d["path"]).read_bytes() for d in manifest["deliverables"]}
    before["runs/baselines/20261202_q3/deep_dive_route1/manifest.json"] = (OUT_DIR / "manifest.json").read_bytes()
    before["runs/baselines/20261202_q3/deep_dive_route1/review.json"] = (OUT_DIR / "review.json").read_bytes()
    proc = subprocess.run([sys.executable, str(OUT_DIR / "step_route1_build.py")], env=env, capture_output=True, text=True)
    diffs = [k for k, v in before.items() if (ROOT / k).read_bytes() != v]
    check("V07", "固定时间戳重跑构建逐字节一致", proc.returncode == 0 and not diffs, f"rc={proc.returncode} diffs={diffs}")

    passed = sum(1 for r in results if r[2])
    print(f"checks {passed}/{len(results)} PASS, anomalies={len(anomalies)}")
    return 0 if len(anomalies) == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
