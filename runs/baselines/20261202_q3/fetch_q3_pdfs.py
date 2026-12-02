#!/usr/bin/env python3
"""Probe CNINFO and download/verify 2026 Q3 official PDFs for the 14-company 2026-12-02 baseline."""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import io
import json
import pathlib
import re
import sys
import time
import urllib.parse

import pymupdf
import requests

REPO = pathlib.Path(__file__).resolve().parents[3]
OUT_DIR = pathlib.Path(__file__).resolve().parent
ORIG_DIR = OUT_DIR / "originals"

TARGET_COMPANIES = [
    ("SZ:002472", "002472", "SZ", "双环传动", "CORE_R04", None),
    ("SZ:300748", "300748", "SZ", "金力永磁", "CORE_R04", None),
    ("SZ:002979", "002979", "SZ", "雷赛智能", "CORE_R04", "sources/collection/originals/002979/q3_2026/DOC-FF9FF939F811355B.pdf"),
    ("SZ:300503", "300503", "SZ", "昊志机电", "CORE_R04", None),
    ("SZ:301510", "301510", "SZ", "固高科技", "CORE_R04", None),
    ("SZ:300607", "300607", "SZ", "拓斯达", "CORE_R04", None),
    ("BJ:920593", "920593", "BJ", "鼎智科技", "CORE_R04", None),
    ("SZ:300433", "300433", "SZ", "蓝思科技", "DEFER_R01", None),
    ("SZ:002747", "002747", "SZ", "埃斯顿", "HOLD_R03", None),
    ("SH:688003", "688003", "SH", "天准科技", "HOLD_R03", "sources/collection/originals/688003/q3_2026/DOC-8A42110589679413.pdf"),
    ("SZ:002997", "002997", "SZ", "瑞鹄模具", "HOLD_R03", "sources/collection/originals/002997/q3_2026/DOC-DF4B091E374334B6.pdf"),
    ("BJ:920570", "920570", "BJ", "坤博精工", "HOLD_R00_HIGH", None),
    ("SZ:301160", "301160", "SZ", "翔楼新材", "HOLD_R00_HIGH", None),
    ("SZ:300918", "300918", "SZ", "南山智尚", "HOLD_R00_HIGH", None),
]

REJECT_WORDS = ("摘要", "英文", "english", "取消", "提示性", "问询", "回复", "说明会", "路演", "关注函", "监管")


def clean_title(raw: str) -> str:
    return re.sub(r"<[^>]+>", "", raw or "").strip()


def load_org_map() -> dict[str, str]:
    data = json.loads((REPO / "sources/p05_cache/szse_stock.json").read_text(encoding="utf-8"))
    return {item["code"]: item["orgId"] for item in data["stockList"]}


def make_session() -> requests.Session:
    s = requests.Session()
    s.trust_env = False
    s.headers.update({
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) robotics-inflection-research/1.0",
        "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
        "Referer": "http://www.cninfo.com.cn/new/commonUrl?url=disclosure/list/notice",
    })
    return s


def request_with_backoff(session: requests.Session, method: str, url: str, **kwargs) -> requests.Response:
    delay = 1.5
    for attempt in range(4):
        try:
            resp = session.request(method, url, timeout=30, **kwargs)
            if resp.status_code in (429, 500, 502, 503, 504):
                raise RuntimeError(f"HTTP {resp.status_code}")
            resp.raise_for_status()
            return resp
        except Exception:
            if attempt == 3:
                raise
            time.sleep(delay * (2 ** attempt))
    raise RuntimeError("unreachable")


Q3_TITLE_RE = re.compile(r"2026\s*年\s*第?\s*三\s*季度报告")


def query_cninfo_q3(session: requests.Session, code: str, org_id: str, exchange: str) -> list[dict]:
    col = "sse" if exchange == "SH" else "szse"
    results = []
    for cat, skey in (("category_sjdbg_szsh", ""), ("", "三季度报告"), ("", "第三季度报告")):
        payload = {
            "pageNum": 1,
            "pageSize": 30,
            "column": col,
            "tabName": "fulltext",
            "plate": "",
            "stock": f"{code},{org_id}",
            "searchkey": skey,
            "secid": "",
            "category": cat,
            "trade": "",
            "seDate": "2026-10-01~2026-12-02",
            "sortName": "",
            "sortType": "",
            "isHLtitle": "true",
        }
        resp = request_with_backoff(
            session,
            "POST",
            "http://www.cninfo.com.cn/new/hisAnnouncement/query",
            data=payload,
        )
        data = resp.json()
        for ann in data.get("announcements") or []:
            title = clean_title(ann.get("announcementTitle", ""))
            low = title.lower()
            if Q3_TITLE_RE.search(title) and not any(w in low for w in REJECT_WORDS):
                results.append(ann)
        if results:
            break
        time.sleep(1.2)
    # Dedupe by announcementId, sort newest disclosure first, prefer 更正/修订 if same date
    seen = {}
    for ann in results:
        seen[ann["announcementId"]] = ann
    items = list(seen.values())
    items.sort(
        key=lambda a: (
            a.get("announcementTime", 0),
            1 if ("更正" in clean_title(a.get("announcementTitle", "")) or "修订" in clean_title(a.get("announcementTitle", ""))) else 0,
        ),
        reverse=True,
    )
    return items


def format_ts_ms(ms: int | None) -> str:
    if not ms:
        return "UNKNOWN"
    tz = dt.timezone(dt.timedelta(hours=8))
    return dt.datetime.fromtimestamp(ms / 1000.0, tz=tz).strftime("%Y-%m-%d")


def verify_pdf(path: pathlib.Path, code: str, stock_name: str) -> tuple[bool, int, str, str]:
    raw = path.read_bytes()
    sha = hashlib.sha256(raw).hexdigest()
    doc = pymupdf.open(path)
    pages = len(doc)
    first_pages_text = "\n".join(doc[i].get_text() for i in range(min(3, pages)))
    doc.close()
    compact = re.sub(r"\s+", "", first_pages_text)
    has_text = len(compact) > 200
    has_q3 = ("2026" in compact and ("第三季度报告" in compact or "三季度报告" in compact))
    has_id = (code in compact or stock_name.replace(" ", "") in compact)
    ok = has_text and has_q3 and has_id and pages >= 3
    status = "VERIFIED_PDF" if ok else f"CHECK_NEEDED(text={has_text},q3={has_q3},id={has_id},pages={pages})"
    return ok, pages, sha, status


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--probe", action="store_true", help="Probe 2 sample companies only (002472 and 920593)")
    args = parser.parse_args()

    org_map = load_org_map()
    session = make_session()
    ORIG_DIR.mkdir(parents=True, exist_ok=True)

    targets = [t for t in TARGET_COMPANIES if (not args.probe or t[1] in {"002472", "920593"})]
    rows = []

    for sid, code, exch, name, group, local_rel in targets:
        org_id = org_map[code]
        time.sleep(1.2)
        anns = query_cninfo_q3(session, code, org_id, exch)
        if args.probe:
            print(f"[PROBE] {sid} {name} org={org_id} hits={len(anns)}")
            for a in anns[:3]:
                print("  ", format_ts_ms(a.get("announcementTime")), clean_title(a.get("announcementTitle", "")), a.get("adjunctUrl"))
            continue

        chosen = anns[0] if anns else None
        ann_title = clean_title(chosen.get("announcementTitle", "")) if chosen else "UNKNOWN"
        ann_date = format_ts_ms(chosen.get("announcementTime")) if chosen else "UNKNOWN"
        ann_url = f"https://static.cninfo.com.cn/{chosen['adjunctUrl']}" if chosen and chosen.get("adjunctUrl") else "UNKNOWN"

        # Reuse local PDF if present AND no newer 更正/修订版 on CNINFO
        use_local = False
        if local_rel and (REPO / local_rel).is_file():
            if not chosen or ("更正" not in ann_title and "修订" not in ann_title):
                use_local = True

        if use_local:
            pdf_path = REPO / local_rel
            source_mode = "REUSED_LOCAL_ORIGINAL"
        elif chosen:
            dest = ORIG_DIR / f"{exch}_{code}_2026Q3.pdf"
            time.sleep(1.2)
            resp = request_with_backoff(session, "GET", ann_url)
            if not resp.content.startswith(b"%PDF"):
                raise RuntimeError(f"Non-PDF response for {sid}: {ann_url}")
            dest.write_bytes(resp.content)
            pdf_path = dest
            source_mode = "CNINFO_DOWNLOADED_NEW"
        else:
            rows.append({
                "security_id": sid,
                "stock_name": name,
                "pool_group": group,
                "source_mode": "NOT_FOUND",
                "disclosure_date": "UNKNOWN",
                "announcement_title": "UNKNOWN",
                "cninfo_url": "UNKNOWN",
                "local_path": "UNKNOWN",
                "pages": "0",
                "bytes": "0",
                "sha256": "UNKNOWN",
                "verify_status": "FAILED_NO_OFFICIAL_Q3",
            })
            print(f"[MISSING] {sid} {name}")
            continue

        ok, pages, sha, status = verify_pdf(pdf_path, code, name)
        rel_path = pdf_path.relative_to(REPO).as_posix()
        sz = pdf_path.stat().st_size
        rows.append({
            "security_id": sid,
            "stock_name": name,
            "pool_group": group,
            "source_mode": source_mode,
            "disclosure_date": ann_date,
            "announcement_title": ann_title,
            "cninfo_url": ann_url,
            "local_path": rel_path,
            "pages": str(pages),
            "bytes": str(sz),
            "sha256": sha,
            "verify_status": status,
        })
        print(f"[{'OK' if ok else 'WARN'}] {sid} {name} | {source_mode} | {ann_date} | {pages}p | {sz}B | {rel_path}")

    if not args.probe:
        inv_path = OUT_DIR / "q3_pdf_inventory.csv"
        buf = io.StringIO()
        cols = list(rows[0].keys())
        w = csv.DictWriter(buf, fieldnames=cols, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
        inv_path.write_bytes(buf.getvalue().encode("utf-8"))
        print(f"Wrote {inv_path.relative_to(REPO)} ({len(rows)} rows)")

    return 0


if __name__ == "__main__":
    sys.exit(main())
