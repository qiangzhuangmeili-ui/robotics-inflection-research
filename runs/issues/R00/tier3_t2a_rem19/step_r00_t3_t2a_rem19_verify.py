#!/usr/bin/env python3
"""Independent verifier for R00 TIER_3 T2a remaining 19 companies (live PyMuPDF V04 physical-page check)."""

from __future__ import annotations

import csv
import hashlib
import json
import os
import pathlib
import re
import subprocess
import sys

import pymupdf

ROOT = pathlib.Path(__file__).resolve().parents[4]
OUT_DIR = pathlib.Path(__file__).resolve().parent


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def read_lf_bytes(p: pathlib.Path) -> bytes:
    return p.read_bytes().replace(b"\r\n", b"\n")


def load_csv(p: pathlib.Path) -> list[dict]:
    with p.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def resolve_pdf(rel_path: str) -> pathlib.Path | None:
    p = ROOT / rel_path
    if p.exists():
        return p
    git_file = ROOT / ".git"
    if git_file.is_file():
        m = re.search(r"gitdir:\s*(.+)", git_file.read_text(encoding="utf-8"))
        if m:
            gd = pathlib.Path(m.group(1).strip())
            if not gd.is_absolute():
                gd = (ROOT / gd).resolve()
            cand = gd.parents[2] / rel_path
            if cand.exists():
                return cand
    return None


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
    release = json.loads((OUT_DIR / "release_r00_tier3_t2a_rem19.json").read_text(encoding="utf-8"))
    s08_acc = json.loads((ROOT / "runs/issues/S08/acceptance_s08_20261126.json").read_text(encoding="utf-8"))
    s08_map = {r["security_id"]: r for r in load_csv(ROOT / "runs/issues/S08/business_verification_candidates.csv")}

    disp = load_csv(OUT_DIR / "tier3_t2a_rem19_dispatch.csv")
    reg = load_csv(OUT_DIR / "tier3_t2a_rem19_register.csv")
    quotes = load_csv(OUT_DIR / "tier3_t2a_rem19_quotes.csv")

    print(f"R00_TIER3_T2A_REM19 verify @ {manifest.get('fixed_now')} root={ROOT}")

    batch_sets = [set(b["companies"]) for b in release["batches"]]
    all_rel = set().union(*batch_sets)
    disjoint = sum(len(s) for s in batch_sets) == len(all_rel) == 19
    all_t3 = all("TIER_3" in s08_map.get(sid, {}).get("r00_priority_tier", "") for sid in all_rel)
    v01_ok = (
        disjoint and len(disp) == 19 and len(reg) == 19
        and {r["security_id"] for r in disp} == all_rel == {r["security_id"] for r in reg}
        and all_t3 and s08_acc.get("decision") == "ACCEPTED_WITH_LIMITS"
    )
    check("V01", "19 家名单(5+5+5+4)互斥且 100% 属 S08 独立验收 TIER_3", v01_ok, f"disjoint={disjoint} all_t3={all_t3}")

    h1_ids = {r["security_id"] for r in reg if r["anchor_period"] == "20260630"}
    m9_ids = {r["security_id"] for r in reg if r["anchor_period"] == "20260930"}
    anchor_bad = [r["security_id"] for r in reg if r["anchor_period"] != s08_map.get(r["security_id"], {}).get("s05_anchor_period")]
    v02_ok = len(h1_ids) == 12 and len(m9_ids) == 7 and not anchor_bad and all(r["knowledge_as_of"] == "2026-10-25" for r in reg)
    check("V02", "知识截止日 2026-10-25，12 家 H1 与 7 家 9M 锚定期与 S08 100% 一致", v02_ok,
          f"h1={len(h1_ids)} m9={len(m9_ids)} bad={anchor_bad}")

    adv = sum(1 for r in reg if r["routing_recommendation"] == "ADVANCE_TO_R01")
    hold = sum(1 for r in reg if r["routing_recommendation"] == "OBSERVE_HOLD")
    defer = sum(1 for r in reg if r["routing_recommendation"] == "OBSERVE_DEFER")
    v03_ok = adv == review.get("advance_to_r01") == 1 and hold == review.get("observe_hold") == 9 and defer == review.get("observe_defer") == 9
    check("V03", f"分流计数(ADV={adv}/HOLD={hold}/DEFER={defer})与 register/review 一致", v03_ok, f"adv={adv} hold={hold} defer={defer}")

    pdf_missing, quote_miss = [], []
    for q in quotes:
        rel = q.get("local_file", "")
        pno = int(q.get("physical_page", "0")) if str(q.get("physical_page", "")).isdigit() else 0
        excerpt = q.get("verbatim_excerpt", "")
        pdf_p = resolve_pdf(rel)
        if pdf_p is None:
            pdf_missing.append(f"{q.get('quote_id')}:{rel}")
            continue
        doc = pymupdf.open(str(pdf_p))
        if not (1 <= pno <= len(doc)):
            quote_miss.append(f"{q.get('quote_id')}:page_oob({pno}/{len(doc)})")
            doc.close()
            continue
        txt = re.sub(r"\s+", "", doc[pno - 1].get_text("text") or "")
        doc.close()
        needle = re.sub(r"\s+", "", excerpt)
        if not needle or needle not in txt:
            quote_miss.append(f"{q.get('quote_id')}:p.{pno}:{excerpt}")
    v04_ok = len(quotes) == 19 and not pdf_missing and not quote_miss
    check("V04", "19/19 引文在盘官方 PDF 物理页逐字实证命中(缺原件强制 FAIL)", v04_ok,
          f"missing={pdf_missing} miss={quote_miss}")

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

    check("V06", "放行边界：SELF_CHECK 不冒充独立验收，不放行 R01，不触碰 #53",
          review.get("review_nature") == "SELF_CHECK"
          and review.get("R01_released") is False
          and review.get("issue_53_touched") is False
          and review.get("issue_53_status") == "OPEN"
          and review.get("manifest_root_digest") == manifest.get("manifest_root_digest"),
          f"review_nature={review.get('review_nature')}")

    env = os.environ.copy()
    env["R00_T3_T2A_REM19_FIXED_NOW"] = manifest["fixed_now"]
    before = {d["path"]: (ROOT / d["path"]).read_bytes() for d in manifest["deliverables"]}
    before["runs/issues/R00/tier3_t2a_rem19/manifest.json"] = (OUT_DIR / "manifest.json").read_bytes()
    before["runs/issues/R00/tier3_t2a_rem19/review.json"] = (OUT_DIR / "review.json").read_bytes()
    proc = subprocess.run([sys.executable, str(OUT_DIR / "step_r00_t3_t2a_rem19_build.py")], env=env, capture_output=True, text=True)
    diffs = [k for k, v in before.items() if (ROOT / k).read_bytes() != v]
    check("V07", "固定时间戳重跑构建逐字节一致", proc.returncode == 0 and not diffs, f"rc={proc.returncode} diffs={diffs}")

    passed = sum(1 for r in results if r[2])
    print(f"checks {passed}/{len(results)} PASS, anomalies={len(anomalies)}")
    return 0 if len(anomalies) == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
