#!/usr/bin/env python3
"""Independent verifier for R04 TIER_3 3-company extension (SZ:300503, SZ:301510, SZ:300748)."""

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
    anomalies = []
    results = []

    def check(vid, name, ok, detail):
        results.append((vid, name, ok, detail))
        print(f"  [{'PASS' if ok else 'FAIL'}] {vid} {name}")
        if not ok:
            print(f"         {detail}")
            anomalies.append(f"{vid}: {detail}")

    manifest = json.loads((OUT_DIR / "manifest.json").read_text(encoding="utf-8"))
    review = json.loads((OUT_DIR / "review.json").read_text(encoding="utf-8"))
    prices = json.loads((OUT_DIR / "market_price_snapshot_20261023_t3.json").read_text(encoding="utf-8"))
    r03_acc = json.loads((ROOT / "runs/issues/R03/tier3_3co/acceptance_r03_t3_20261202.json").read_text(encoding="utf-8"))

    disp = load_csv(OUT_DIR / "valuation_dispatch.csv")
    scen = load_csv(OUT_DIR / "valuation_scenarios.csv")
    assump = load_csv(OUT_DIR / "assumption_register.csv")

    print(f"R04_TIER3_3CO verify @ {manifest.get('fixed_now')} root={ROOT}")

    # V01: Exact 3 evaluated H1 companies matching accepted R03_TIER3_3CO
    expected_sids = {"SZ:300503", "SZ:301510", "SZ:300748"}
    check("V01", "3 家评估(全部 H1 锚定)与 R03_TIER3_3CO 独立验收 100% 一致",
          len(disp) == 3 and len(scen) == 9 and len(assump) == 15
          and {r["security_id"] for r in disp} == expected_sids
          and all(r["anchor_period"] == "20260630" for r in disp)
          and r03_acc.get("decision") == "ACCEPTED_WITH_LIMITS",
          f"disp={len(disp)} scen={len(scen)} assump={len(assump)} r03={r03_acc.get('decision')}")

    # V02: Same-day 2026-10-23 prices, exact PDF OCF facts & arithmetic recomputation for all 9 scenarios
    expected_ocf = {
        "SZ:300503": 51623946.38,
        "SZ:301510": -824116.02,
        "SZ:300748": 1205874754.47,
    }
    arith_bad = []
    for r in scen:
        sid = r["security_id"]
        px = float(r["close_price_cny"])
        sh = int(r["total_shares"])
        mcap = float(r["market_cap_cny"])
        e_rev = float(r["fy2026e_rev_cny_assumption"])
        e_np = float(r["fy2026e_deducted_np_cny_assumption"])
        fy25_np = float(r["fy2025_deducted_np_cny_fact"])
        ocf = float(r["anchor_ocf_cny_fact"])
        if abs(ocf - expected_ocf[sid]) > 0.005:
            arith_bad.append(f"{sid}:ocf")
        if r["price_as_of_date"] != "2026-10-23" or abs(px - prices["securities"][sid]["close"]) > 1e-6:
            arith_bad.append(f"{sid}:price")
        if abs(mcap - round(px * sh, 2)) > 0.02:
            arith_bad.append(f"{sid}:mcap")
        if abs(float(r["static_fy2025_deducted_pe_fact"]) - round(mcap / fy25_np, 2)) > 0.02:
            arith_bad.append(f"{sid}:static_pe")
        if abs(float(r["implied_fy2026e_deducted_pe"]) - round(mcap / e_np, 2)) > 0.02:
            arith_bad.append(f"{sid}:{r['scenario']}:pe")
        if abs(float(r["implied_fy2026e_ps"]) - round(mcap / e_rev, 2)) > 0.02:
            arith_bad.append(f"{sid}:{r['scenario']}:ps")
        if abs(float(r["required_fy2026e_deducted_np_at_30x_pe_cny"]) - round(mcap / 30.0, 2)) > 0.02:
            arith_bad.append(f"{sid}:{r['scenario']}:req30")
    check("V02", "全部 9 条情景同日价格(2026-10-23)与市值/PE/PS/30×倒推利润 100% 精确可复算",
          not arith_bad, f"arith_bad={arith_bad}")

    # V03: FACT vs SCENARIO_ASSUMPTION separation + RH04 & Jinli A+H / 5.61% / RH02 constraints preserved
    by_sid = {sid: [r for r in scen if r["security_id"] == sid] for sid in expected_sids}
    c_ok = (
        all(r["fact_or_assumption"] in ("FACT", "SCENARIO_ASSUMPTION") for r in assump)
        and all("RH04" in r["valuation_scope_basis"] and "69.96%" in r["valuation_scope_basis"] for r in by_sid["SZ:300503"])
        and all("RH04" in r["valuation_scope_basis"] and "-0.010" in r["valuation_scope_basis"] for r in by_sid["SZ:301510"])
        and all("5.61%" in r["valuation_scope_basis"] and "73.87%" in r["valuation_scope_basis"] and "RH02" in r["valuation_scope_basis"] and "A+H" in r["valuation_scope_basis"] for r in by_sid["SZ:300748"])
    )
    check("V03", "事实与假设严格分离，RH04/占比/RH02/A+H 边界完整继承", c_ok, "constraints_ok")

    # V04: No buy/sell advice, target prices, or return promises
    forbidden = ["强烈推荐", "买入评级", "卖出评级", "目标价为", "目标价：", "保证收益", "自动下单"]
    ho_txt = (OUT_DIR / "handoff.md").read_text(encoding="utf-8")
    hits = [w for w in forbidden if w in ho_txt or any(w in str(r.values()) for r in scen)]
    check("V04", "无买卖指令、目标价或收益承诺", not hits, f"hits={hits}")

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
          f"in_bad={in_bad} deliv_bad={deliv_bad} crlf={crlf_bad} root_ok={root_ok}")

    # V06: Release guardrails
    check("V06", "放行边界：SELF_CHECK 不冒充独立验收，#53 OPEN 未触碰",
          review.get("review_nature") == "SELF_CHECK"
          and review.get("issue_53_touched") is False
          and review.get("issue_53_status") == "OPEN"
          and review.get("manifest_root_digest") == manifest.get("manifest_root_digest"),
          f"review_nature={review.get('review_nature')}")

    # V07: Fixed-timestamp byte-identical rebuild
    env = os.environ.copy()
    env["R04_T3_FIXED_NOW"] = manifest["fixed_now"]
    before = {d["path"]: (ROOT / d["path"]).read_bytes() for d in manifest["deliverables"]}
    before["runs/issues/R04/tier3_3co/manifest.json"] = (OUT_DIR / "manifest.json").read_bytes()
    before["runs/issues/R04/tier3_3co/review.json"] = (OUT_DIR / "review.json").read_bytes()
    proc = subprocess.run([sys.executable, str(OUT_DIR / "step_r04_t3_build.py")], env=env, capture_output=True, text=True)
    diffs = [k for k, v in before.items() if (ROOT / k).read_bytes() != v]
    check("V07", "固定时间戳重跑构建逐字节一致", proc.returncode == 0 and not diffs, f"rc={proc.returncode} diffs={diffs}")

    passed = sum(1 for r in results if r[2])
    print(f"checks {passed}/{len(results)} PASS, anomalies={len(anomalies)}")
    return 0 if len(anomalies) == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
