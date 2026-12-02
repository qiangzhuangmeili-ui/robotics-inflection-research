#!/usr/bin/env python3
"""Independent verifier for the 2026-12-02 lightweight 14-company Q3 baseline."""

from __future__ import annotations

import csv
import hashlib
import json
import os
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[3]
OUT_DIR = pathlib.Path(__file__).resolve().parent

EXPECTED_14 = {
    "SZ:002472", "SZ:300748", "SZ:002979", "SZ:300503", "SZ:301510", "SZ:300607", "BJ:920593",
    "SZ:300433", "SZ:002747", "SH:688003", "SZ:002997", "BJ:920570", "SZ:301160", "SZ:300918",
}
EXPECTED_CORE7 = {"SZ:002472", "SZ:300748", "SZ:002979", "SZ:300503", "SZ:301510", "SZ:300607", "BJ:920593"}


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
    prices = json.loads((OUT_DIR / "market_price_snapshot_20261202.json").read_text(encoding="utf-8"))

    inv = load_csv(OUT_DIR / "q3_pdf_inventory.csv")
    fin = load_csv(OUT_DIR / "q3_financials_14co.csv")
    hc = load_csv(OUT_DIR / "q3_health_check_14co.csv")
    scen = load_csv(OUT_DIR / "valuation_scenarios_20261202.csv")
    comp = load_csv(OUT_DIR / "baseline_comparison_20261202_vs_20261023.csv")

    print(f"BASELINE_20261202_Q3 verify @ {manifest.get('fixed_now')} root={ROOT}")

    # V01: Exact 14-company & 7-core-company coverage
    v01_ok = (
        len(inv) == 14 and len(fin) == 14 and len(hc) == 14
        and {r["security_id"] for r in inv} == EXPECTED_14
        and {r["security_id"] for r in fin} == EXPECTED_14
        and {r["security_id"] for r in hc} == EXPECTED_14
        and all(r["verify_status"] == "VERIFIED_PDF" for r in inv)
        and len(comp) == 7 and {r["security_id"] for r in comp} == EXPECTED_CORE7
        and len(scen) == 21 and {r["security_id"] for r in scen} == EXPECTED_CORE7
    )
    check("V01", "14 家三季报 PDF 与财报/体检覆盖 100%，7 家核心 21 条情景完整",
          v01_ok, f"inv={len(inv)} fin={len(fin)} hc={len(hc)} comp={len(comp)} scen={len(scen)}")

    # V02: Independent arithmetic recomputation on financials, scenarios & 2026-12-02 vs 2026-10-23 deltas
    arith_bad = []
    fin_map = {r["security_id"]: r for r in fin}
    for r in fin:
        sid = r["security_id"]
        px = float(r["close_20261202_cny"])
        sh = int(r["shares_20260930"])
        mcap = float(r["market_cap_20261202_cny"])
        rev9 = float(r["rev_9m_cny"])
        cost9 = float(r["cost_9m_cny"])
        np9 = float(r["np_9m_cny"])
        ocf9 = float(r["ocf_9m_cny"])
        snap = prices["securities"][sid]
        if snap["trade_date"] != "2026-12-02" or abs(px - snap["close"]) > 1e-6:
            arith_bad.append(f"{sid}:price")
        if abs(mcap - round(px * sh, 2)) > 0.02:
            arith_bad.append(f"{sid}:mcap")
        if abs(float(r["gm_9m_pct"]) - round((rev9 - cost9) / rev9 * 100.0, 2)) > 0.02:
            arith_bad.append(f"{sid}:gm")
        if np9 > 0 and abs(float(r["m08_9m_ocf_to_np"]) - round(ocf9 / np9, 4)) > 0.0002:
            arith_bad.append(f"{sid}:m08")

    for r in scen:
        sid = r["security_id"]
        mcap = float(r["market_cap_cny"])
        fy25_np = float(r["fy2025_deducted_np_cny_fact"])
        e_rev = float(r["fy2026e_rev_cny_assumption"])
        e_np = float(r["fy2026e_deducted_np_cny_assumption"])
        if abs(mcap - float(fin_map[sid]["market_cap_20261202_cny"])) > 0.02:
            arith_bad.append(f"{sid}:{r['scenario']}:mcap_link")
        if abs(float(r["static_fy2025_deducted_pe_fact"]) - round(mcap / fy25_np, 2)) > 0.02:
            arith_bad.append(f"{sid}:{r['scenario']}:static_pe")
        if abs(float(r["implied_fy2026e_deducted_pe"]) - round(mcap / e_np, 2)) > 0.02:
            arith_bad.append(f"{sid}:{r['scenario']}:pe")
        if abs(float(r["implied_fy2026e_ps"]) - round(mcap / e_rev, 2)) > 0.02:
            arith_bad.append(f"{sid}:{r['scenario']}:ps")
        if abs(float(r["required_fy2026e_deducted_np_at_30x_pe_cny"]) - round(mcap / 30.0, 2)) > 0.02:
            arith_bad.append(f"{sid}:{r['scenario']}:req30")

    for r in comp:
        sid = r["security_id"]
        opx = float(r["old_close_20261023_cny"])
        npx = float(r["new_close_20261202_cny"])
        omcap = float(r["old_mcap_20261023_cny"])
        nmcap = float(r["new_mcap_20261202_cny"])
        obase = float(r["old_base_2026e_np_cny"])
        nbase = float(r["new_base_2026e_np_cny"])
        if abs(float(r["price_chg_pct"]) - round((npx - opx) / opx * 100.0, 2)) > 0.02:
            arith_bad.append(f"{sid}:pchg")
        if abs(float(r["mcap_chg_pct"]) - round((nmcap - omcap) / omcap * 100.0, 2)) > 0.02:
            arith_bad.append(f"{sid}:mchg")
        if abs(float(r["new_mcap_on_old_base_pe_1202"]) - round(nmcap / obase, 2)) > 0.02:
            arith_bad.append(f"{sid}:pe_old_base")
        if abs(float(r["new_implied_base_pe_1202"]) - round(nmcap / nbase, 2)) > 0.02:
            arith_bad.append(f"{sid}:pe_new_base")

    check("V02", "14 家财务比率与 7 家新旧基线市值/PE/PS/涨跌幅 100% 可独立复算",
          not arith_bad, f"arith_bad={arith_bad}")

    # V03: FACT vs SCENARIO_ASSUMPTION separation, UNKNOWN discipline, Jinli A+H & Dingzhi CSRC notice
    unknown_ok = all(
        (r["pure_robot_rev_9m_cny"] == "UNKNOWN" if r["security_id"] != "SZ:300503" else float(r["pure_robot_rev_9m_cny"]) == 25386000.0)
        for r in fin
    )
    rep_txt = (OUT_DIR / "REPORT.md").read_text(encoding="utf-8")
    v03_ok = (
        unknown_ok
        and all(r["record_nature"] == "FACT_PLUS_SCENARIO_ASSUMPTION" for r in scen)
        and "A+H" in rep_txt and "54.98%" in rep_txt and "立案告知书" in rep_txt
    )
    check("V03", "事实与假设严格分离、未披露计 UNKNOWN、金力 A+H 折价与鼎智立案事实完备",
          v03_ok, f"unknown_ok={unknown_ok}")

    # V04: Compliance check (no target prices, buy/sell advice, or return promises)
    forbidden = ["强烈推荐", "买入评级", "卖出评级", "目标价为", "目标价：", "保证收益", "自动下单"]
    hits = [w for w in forbidden if w in rep_txt or any(w in str(r.values()) for r in scen)]
    check("V04", "无目标价预测、买卖建议或收益承诺", not hits, f"hits={hits}")

    # V05: Manifest SHA-256, root digest, pure LF, no BOM
    in_bad, deliv_bad, crlf_bad, bom_bad = [], [], [], []
    for item in manifest["inputs"]:
        b = read_lf_bytes(ROOT / item["path"])
        if len(b) != item["bytes"] or sha256_bytes(b) != item["sha256"]:
            in_bad.append(item["path"])
    for item in manifest["deliverables"]:
        b = (ROOT / item["path"]).read_bytes()
        if b"\r\n" in b:
            crlf_bad.append(item["path"])
        if b.startswith(b"\xef\xbb\xbf"):
            bom_bad.append(item["path"])
        if len(b) != item["bytes"] or sha256_bytes(b) != item["sha256"]:
            deliv_bad.append(item["path"])
    root_ok = sha256_bytes("\n".join(f"{d['path']}:{d['sha256']}" for d in sorted(manifest["deliverables"], key=lambda x: x["path"])).encode("utf-8")) == manifest["manifest_root_digest"]
    check("V05", "manifest 输入/交付 SHA-256 与根摘要精确匹配，全部纯 LF 无 BOM",
          not in_bad and not deliv_bad and not crlf_bad and not bom_bad and root_ok,
          f"in_bad={in_bad} deliv_bad={deliv_bad} crlf={crlf_bad} bom={bom_bad} root_ok={root_ok}")

    # V06: Guardrails (#53 OPEN untouched, R04 old baseline & control files untouched)
    diff_proc = subprocess.run(
        ["git", "-C", str(ROOT), "status", "--porcelain", "--", "runs/issues/R04", "data/active_issue.json", "PROJECT_STATE.json"],
        capture_output=True, text=True,
    )
    old_dirty = [ln for ln in diff_proc.stdout.splitlines() if ln.strip() and not ln.startswith("??")]
    check("V06", "旧固定基线 runs/issues/R04 及控制文件零修改，#53 OPEN 未触碰，SELF_CHECK 边界明晰",
          review.get("review_nature") == "SELF_CHECK"
          and review.get("issue_53_touched") is False
          and review.get("issue_53_status") == "OPEN"
          and review.get("old_baseline_untouched") is True
          and review.get("manifest_root_digest") == manifest.get("manifest_root_digest")
          and not old_dirty,
          f"old_dirty={old_dirty} review={review.get('review_nature')}")

    # V07: Fixed-timestamp byte-identical rebuild
    env = os.environ.copy()
    env["B20261202_FIXED_NOW"] = manifest["fixed_now"]
    before = {d["path"]: (ROOT / d["path"]).read_bytes() for d in manifest["deliverables"]}
    before["runs/baselines/20261202_q3/manifest.json"] = (OUT_DIR / "manifest.json").read_bytes()
    before["runs/baselines/20261202_q3/review.json"] = (OUT_DIR / "review.json").read_bytes()
    proc = subprocess.run([sys.executable, str(OUT_DIR / "step_b20261202_build.py")], env=env, capture_output=True, text=True)
    diffs = [k for k, v in before.items() if (ROOT / k).read_bytes() != v]
    check("V07", "固定时间戳重跑构建逐字节一致", proc.returncode == 0 and not diffs, f"rc={proc.returncode} diffs={diffs}")

    passed = sum(1 for r in results if r[2])
    print(f"checks {passed}/{len(results)} PASS, anomalies={len(anomalies)}")
    return 0 if len(anomalies) == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
