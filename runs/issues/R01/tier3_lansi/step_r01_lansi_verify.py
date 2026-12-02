#!/usr/bin/env python3
"""Independent verifier for R01 TIER_3 Lansi Technology (SZ:300433)."""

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
    attr = json.loads((OUT_DIR / "attribution_review.json").read_text(encoding="utf-8"))
    r00_acc = json.loads((ROOT / "runs/issues/R00/tier3_t2a_rem19/acceptance_r00_t3_t2a_rem19_20261202.json").read_text(encoding="utf-8"))

    disp = load_csv(OUT_DIR / "financial_attribution_dispatch.csv")
    scope = load_csv(OUT_DIR / "robot_revenue_scope.csv")
    s05_dec = next(r for r in load_csv(ROOT / "runs/issues/S05/quality_decision_log.csv") if r["security_id"] == "SZ:300433")
    s05_flags = {r["metric_id"]: r for r in load_csv(ROOT / "runs/issues/S05/quality_flags.csv") if r["security_id"] == "SZ:300433"}

    print(f"R01_TIER3_LANSI verify @ {manifest.get('fixed_now')} root={ROOT}")

    check("V01", "名单(SZ:300433 蓝思科技)与 R00_TIER3_T2A_REM19 独立验收 ADVANCE_TO_R01 一致",
          len(disp) == 1 and len(scope) == 1 and disp[0]["security_id"] == "SZ:300433"
          and r00_acc.get("decision") == "ACCEPTED_WITH_LIMITS" and "SZ:300433" in r00_acc.get("advance_to_r01", []),
          f"r00={r00_acc.get('decision')}")

    co = attr["companies"][0]
    fm = co["financial_metrics_from_s02_s05"]
    s05_mismatches = []
    for mid, r in s05_flags.items():
        got = fm["s05_quality_flags"].get(mid, {})
        for k in ("rh", "metric_status", "metric_value", "rh_status"):
            if got.get(k) != r.get(k):
                s05_mismatches.append(f"{mid}:{k}")
    check("V02", "S05 5 项质量指标与 RH06 触发 / RH02 待判 100% 精确对齐",
          not s05_mismatches and fm["rh_triggered"] == s05_dec["rh_triggered"] == "RH06" and fm["rh_pending"] == s05_dec["rh_pending"] == "RH02",
          f"mismatches={s05_mismatches}")

    check("V03", "锚定期 20260630、知识截止日 2026-10-25、补录 H1 子公司营收 7.62 亿且纯机器人严守 UNKNOWN",
          disp[0]["anchor_period"] == "20260630" and disp[0]["knowledge_as_of"] == "2026-10-25"
          and scope[0]["h1_2026_robot_rev_cny"] == "761747665.42_SUBSIDIARY_MIXED"
          and scope[0]["h1_2026_pure_robot_rev_cny"] == "UNKNOWN",
          "anchor_subsidiary_and_unknown_ok")

    check("V04", "分流裁决(R03_OBSERVE_OR_DEFER=1, R03_PRIORITY_A=0)跨表与 review.json 一致",
          disp[0]["r03_priority_bucket"] == "R03_OBSERVE_OR_DEFER"
          and co["r03_priority_bucket"] == "R03_OBSERVE_OR_DEFER"
          and review.get("r03_priority_a") == 0 and review.get("r03_observe_or_defer") == 1,
          f"bucket={disp[0]['r03_priority_bucket']}")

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

    check("V06", "放行边界：SELF_CHECK 不冒充独立验收，不放行 R03，不触碰 #53",
          review.get("review_nature") == "SELF_CHECK"
          and review.get("R03_released") is False
          and review.get("issue_53_touched") is False
          and review.get("issue_53_status") == "OPEN"
          and review.get("manifest_root_digest") == manifest.get("manifest_root_digest"),
          f"review_nature={review.get('review_nature')}")

    env = os.environ.copy()
    env["R01_LANSI_FIXED_NOW"] = manifest["fixed_now"]
    before = {d["path"]: (ROOT / d["path"]).read_bytes() for d in manifest["deliverables"]}
    before["runs/issues/R01/tier3_lansi/manifest.json"] = (OUT_DIR / "manifest.json").read_bytes()
    before["runs/issues/R01/tier3_lansi/review.json"] = (OUT_DIR / "review.json").read_bytes()
    proc = subprocess.run([sys.executable, str(OUT_DIR / "step_r01_lansi_build.py")], env=env, capture_output=True, text=True)
    diffs = [k for k, v in before.items() if (ROOT / k).read_bytes() != v]
    check("V07", "固定时间戳重跑构建逐字节一致", proc.returncode == 0 and not diffs, f"rc={proc.returncode} diffs={diffs}")

    passed = sum(1 for r in results if r[2])
    print(f"checks {passed}/{len(results)} PASS, anomalies={len(anomalies)}")
    return 0 if len(anomalies) == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
