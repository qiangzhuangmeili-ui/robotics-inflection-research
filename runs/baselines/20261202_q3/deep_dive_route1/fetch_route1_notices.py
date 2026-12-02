#!/usr/bin/env python3
"""Fetch official CNINFO notices for Route 1 deep-dive (BJ:920593 governance & SZ:002472 Huandong spin-off)."""

from __future__ import annotations

import csv
import datetime as dt
import hashlib
import io
import json
import pathlib
import re
import sys
import time

import pymupdf
import requests

REPO = pathlib.Path(__file__).resolve().parents[4]
OUT_DIR = pathlib.Path(__file__).resolve().parent
ORIG_DIR = OUT_DIR / "originals"


def clean_title(raw: str) -> str:
    return re.sub(r"<[^>]+>", "", raw or "").strip()


def format_ts_ms(ms: int | None) -> str:
    if not ms:
        return "UNKNOWN"
    tz = dt.timezone(dt.timedelta(hours=8))
    return dt.datetime.fromtimestamp(ms / 1000.0, tz=tz).strftime("%Y-%m-%d")


def make_session() -> requests.Session:
    s = requests.Session()
    s.trust_env = False
    s.headers.update({
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) robotics-inflection-research/1.0",
        "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
        "Referer": "http://www.cninfo.com.cn/new/commonUrl?url=disclosure/list/notice",
    })
    return s


def query_all(session: requests.Session, code: str, org_id: str, se_date: str, searchkey: str = "") -> list[dict]:
    items = []
    seen = set()
    for page in range(1, 10):
        time.sleep(1.2)
        resp = session.post(
            "http://www.cninfo.com.cn/new/hisAnnouncement/query",
            data={
                "pageNum": page,
                "pageSize": 30,
                "column": "szse",
                "tabName": "fulltext",
                "plate": "",
                "stock": f"{code},{org_id}",
                "searchkey": searchkey,
                "secid": "",
                "category": "",
                "trade": "",
                "seDate": se_date,
                "sortName": "",
                "sortType": "",
                "isHLtitle": "true",
            },
            timeout=30,
        )
        resp.raise_for_status()
        data = resp.json()
        total = data.get("totalAnnouncement") or 0
        anns = data.get("announcements") or []
        if not anns:
            break
        for a in anns:
            aid = a["announcementId"]
            if aid not in seen:
                seen.add(aid)
                items.append(a)
        if len(items) >= total:
            break
    return items


def download_and_verify(session: requests.Session, sid: str, name: str, topic: str, ann: dict, fname: str) -> dict:
    ORIG_DIR.mkdir(parents=True, exist_ok=True)
    url = f"https://static.cninfo.com.cn/{ann['adjunctUrl']}"
    title = clean_title(ann.get("announcementTitle", ""))
    d_date = format_ts_ms(ann.get("announcementTime"))
    time.sleep(1.2)
    resp = session.get(url, timeout=30)
    resp.raise_for_status()
    if not resp.content.startswith(b"%PDF"):
        raise RuntimeError(f"Non-PDF from {url}")
    dest = ORIG_DIR / fname
    dest.write_bytes(resp.content)
    doc = pymupdf.open(dest)
    pages = len(doc)
    text_len = sum(len(doc[i].get_text().strip()) for i in range(pages))
    doc.close()
    return {
        "security_id": sid,
        "stock_name": name,
        "topic": topic,
        "disclosure_date": d_date,
        "announcement_title": title,
        "cninfo_url": url,
        "local_path": dest.relative_to(REPO).as_posix(),
        "pages": str(pages),
        "bytes": str(len(resp.content)),
        "sha256": hashlib.sha256(resp.content).hexdigest(),
        "text_chars": str(text_len),
        "verify_status": "VERIFIED_PDF" if text_len > 100 else "IMAGE_OR_SHORT_PDF",
    }


def main() -> int:
    s = make_session()
    rows = []

    # 1. BJ:920593 鼎智科技: scan 2025-01-01~2026-12-02 for 立案/减持/监管/问询/控制权/变更
    dz_anns = query_all(s, "920593", "gfbj0873593", "2025-01-01~2026-12-02")
    print(f"BJ:920593 total announcements (2025-2026): {len(dz_anns)}")
    dz_hits = []
    for a in dz_anns:
        t = clean_title(a.get("announcementTitle", ""))
        if any(k in t for k in ("立案", "减持", "监管", "问询", "警示", "处罚", "控制", "董事长", "董事辞", "辞职", "赛仑特")):
            dz_hits.append((format_ts_ms(a.get("announcementTime")), t, a))
    for d, t, _ in dz_hits:
        print(f"  [920593] {d} | {t}")

    # Download key 920593 notices (立案 + 减持 + 控制/董事长变更)
    for d, t, a in dz_hits:
        if any(k in t for k in ("立案", "减持", "警示", "监管", "控制", "董事长")):
            if "预披露" in t or "说明会" in t:
                continue
            aid = a["announcementId"]
            fname = f"BJ_920593_{d.replace('-','')}_{aid}.pdf"
            row = download_and_verify(s, "BJ:920593", "鼎智科技", "GOVERNANCE_CSRC_CASE", a, fname)
            rows.append(row)
            print(f"    SAVED {fname} ({row['pages']}p, {row['verify_status']})")

    # 2. SZ:002472 双环传动: search 环动 / 分拆 in 2025-01-01~2026-12-02
    sh_anns = query_all(s, "002472", "9900014368", "2025-01-01~2026-12-02", searchkey="环动")
    print(f"SZ:002472 '环动' hits (2025-2026): {len(sh_anns)}")
    for a in sh_anns:
        d = format_ts_ms(a.get("announcementTime"))
        t = clean_title(a.get("announcementTitle", ""))
        print(f"  [002472] {d} | {t}")
        if any(k in t for k in ("终止分拆", "分拆所属子公司", "股东会决议")):
            if "法律意见书" in t or "独立财务顾问" in t or "独立董事" in t or "提示性" in t:
                continue
            aid = a["announcementId"]
            fname = f"SZ_002472_{d.replace('-','')}_{aid}.pdf"
            row = download_and_verify(s, "SZ:002472", "双环传动", "HUANDONG_SPINOFF_TERM", a, fname)
            rows.append(row)
            print(f"    SAVED {fname} ({row['pages']}p, {row['verify_status']})")

    if rows:
        buf = io.StringIO()
        w = csv.DictWriter(buf, fieldnames=list(rows[0].keys()), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
        (OUT_DIR / "notice_inventory.csv").write_bytes(buf.getvalue().encode("utf-8"))
        print(f"Wrote notice_inventory.csv ({len(rows)} rows)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
