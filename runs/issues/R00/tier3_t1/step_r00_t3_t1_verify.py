#!/usr/bin/env python3
"""Independent verifier for R00 TIER_3 T1 (10 companies, live PyMuPDF verbatim physical-page V04 check)."""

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
    """Resolve local PDF from current root or main repo if running inside a detached worktree."""
    p = ROOT / rel_path
    if p.exists():
        return p
    # Fallback to main repo originals directory when running in a detached git worktree
    # (git worktrees do not duplicate the untracked/junctioned sources/collection/originals folder)
    git_file = ROOT / ".git"
    if git_file.is_file():
        m = re.search(r"gitdir:\s*(.+)", git_file.read_text(encoding="utf-8"))
        if m:
            gd = pathlib.Path(m.group(1).strip())
            if not gd.is_absolute():
                gd = (ROOT / gd).resolve()
            # gd is <main_repo>/.git/worktrees/<name>
            main_repo = gd.parents[2]
            cand = main_repo / rel_path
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
    release = json.loads((OUT_DIR / "release_r00_tier3_t1.json").read_text(encoding="utf-8"))
    s08_acc = json.loads((ROOT / "runs/issues/S08/acceptance_s08_20261126.json").read_text(encoding="utf-8"))
    s08_map = {r["security_id"]: r for r in load_csv(ROOT / "runs/issues/S08/business_verification_candidates.csv")}

    disp = load_csv(OUT_DIR / "tier3_t1_batch_dispatch.csv")
    reg = load_csv(OUT_DIR / "tier3_t1_register.csv")
    quotes = load_csv(OUT_DIR / "tier3_t1_evidence_quotes.csv")

    print(f"R00_TIER3_T1 verify @ {manifest.get('fixed_now')} root={ROOT}")

    # V01: Exact 10 companies across 2 batches (5+5), all belong to S08 TIER_3
    b1 = set(release["batches"][0]["companies"])
    b2 = set(release["batches"][1]["companies"])
    all_rel = b1 | b2
    req_reg_cols = {"security_id", "stock_name", "anchor_period", "routing_recommendation", "knowledge_as_of"}
    cols_ok = bool(reg) and req_reg_cols.issubset(reg[0].keys()) and bool(disp) and "security_id" in disp[0]
    disp_ids = [r.get("security_id") for r in disp]
    reg_ids = [r.get("security_id") for r in reg]
    all_t3 = all("TIER_3" in s08_map.get(sid, {}).get("r00_priority_tier", "") for sid in all_rel)
    v01_ok = (
        cols_ok and len(b1) == 5 and len(b2) == 5 and len(b1 & b2) == 0
        and set(disp_ids) == all_rel == set(reg_ids) and len(reg_ids) == 10
        and all_t3 and s08_acc.get("decision") == "ACCEPTED_WITH_LIMITS"
    )
    check("V01", "10 家名单(5+5)互斥且 100% 属 S08 独立验收 TIER_3", v01_ok, f"cols_ok={cols_ok} all_t3={all_t3}")

    # V02: Knowledge cutoff & H1(9) vs 9M(1) strict anchor separation
    h1_ids = {r.get("security_id") for r in reg if r.get("anchor_period") == "20260630"}
    m9_ids = {r.get("security_id") for r in reg if r.get("anchor_period") == "20260930"}
    anchor_bad = [r.get("security_id") for r in reg if r.get("anchor_period") != s08_map.get(r.get("security_id", ""), {}).get("s05_anchor_period")]
    v02_ok = len(h1_ids) == 9 and m9_ids == {"SH:688475"} and not anchor_bad and all(r.get("knowledge_as_of") == "2026-10-25" for r in reg)
    check("V02", "知识截止日 2026-10-25，9 家 H1 与 1 家 9M(萤石网络)锚定期严格分离", v02_ok,
          f"h1={len(h1_ids)} m9={sorted(m9_ids)} bad={anchor_bad}")

    # V03: Routing counts match register
    adv = sum(1 for r in reg if r.get("routing_recommendation") == "ADVANCE_TO_R01")
    hold = sum(1 for r in reg if r.get("routing_recommendation") == "OBSERVE_HOLD")
    defer = sum(1 for r in reg if r.get("routing_recommendation") == "OBSERVE_DEFER")
    v03_ok = adv == review.get("advance_to_r01") and hold == review.get("observe_hold") and defer == review.get("observe_defer") and adv + hold + defer == 10
    check("V03", f"分流计数(ADV={adv}/HOLD={hold}/DEFER={defer})与 register/review 一致", v03_ok, f"adv={adv} hold={hold} defer={defer}")

    # V04: Live PyMuPDF verbatim physical-page quote verification (FAIL if PDF missing or quote absent)
    pdf_missing = []
    quote_miss = []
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
    v04_ok = len(quotes) == 22 and not pdf_missing and not quote_miss
    check("V04", f"22/22 引文在盘官方 PDF 物理页逐字实证命中(缺原件强制 FAIL)", v04_ok,
          f"n={len(quotes)} missing={pdf_missing} miss={quote_miss}")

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
        and review.get("R01_released") is False
        and review.get("issue_53_touched") is False
        and review.get("issue_53_status") == "OPEN"
    )
    check("V06", "放行边界：SELF_CHECK 不冒充独立验收，不放行 R01，不触碰 #53", v06_ok, f"nature={review.get('review_nature')}")

    # V07: Fixed-timestamp byte-identical rebuild
    env = os.environ.copy()
    env["R00_T3_T1_FIXED_NOW"] = manifest["fixed_now"]
    before = {d["path"]: (ROOT / d["path"]).read_bytes() for d in manifest["deliverables"]}
    before["runs/issues/R00/tier3_t1/manifest.json"] = (OUT_DIR / "manifest.json").read_bytes()
    before["runs/issues/R00/tier3_t1/review.json"] = (OUT_DIR / "review.json").read_bytes()
    proc = subprocess.run([sys.executable, str(OUT_DIR / "step_r00_t3_t1_build.py")], env=env, capture_output=True, text=True)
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
