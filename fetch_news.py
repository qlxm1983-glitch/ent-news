#!/usr/bin/env python3
"""연예·방송 뉴스 RSS를 안전 필터링해 data.json으로 저장합니다.

표준 라이브러리만 사용하므로 pip install이 필요 없습니다.
기사 본문과 사진 URL은 저장하지 않고 제목·언론사·원문 링크·날짜만 저장합니다.
"""

import hashlib
import json
import os
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

RSS_URL = (
    "https://news.google.com/rss/headlines/section/topic/"
    "ENTERTAINMENT?hl=ko&gl=KR&ceid=KR:ko"
)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(BASE_DIR, "data.json")
KST = timezone(timedelta(hours=9))
MAX_ITEMS = 30

BLOCKED_KEYWORDS = [
    "열애", "불륜", "이혼", "파경", "결별", "폭로", "학폭", "마약",
    "음주", "기소", "고소", "피소", "경찰", "검찰", "구속", "혐의",
    "논란", "사과", "갑질", "성폭행", "성추행", "의혹", "루머",
    "사망", "별세", "부고", "탈세", "불법", "체포", "징역", "재판",
    "폭행", "좌파", "우파", "정치", "악재", "임신", "탄핵", "국힘", "민주당",
]

THUMB_RULES = [
    ("music", ["음악", "콘서트", "시상식", "신곡", "앨범", "무대", "가수", "컴백", "K팝", "가요", "데뷔", "쇼케이스"]),
    ("good", ["기부", "미담", "선행", "봉사", "후원"]),
    ("variety", ["예능", "방송", "출연", "MC", "시즌"]),
    ("drama", ["드라마", "넷플릭스", "영화", "시리즈", "극장", "개봉", "배우", "연기"]),
]


def thumb_type(title):
    for kind, keywords in THUMB_RULES:
        if any(keyword in title for keyword in keywords):
            return kind
    return "hot"


def split_title_source(raw_title, source_text):
    title = re.sub(r"\s+", " ", (raw_title or "")).strip()
    source = (source_text or "").strip()
    if source and title.endswith(" - " + source):
        title = title[: -(len(source) + 3)].strip()
    elif " - " in title:
        possible_title, possible_source = title.rsplit(" - ", 1)
        if possible_title and 1 < len(possible_source) <= 30:
            title = possible_title.strip()
            source = source or possible_source.strip()
    return title, source or "원문"


def parse_published(value):
    try:
        parsed = parsedate_to_datetime(value)
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(KST).isoformat()
    except Exception:
        return datetime.now(KST).isoformat()


def make_id(title, url):
    return hashlib.sha1((title + "|" + url).encode("utf-8")).hexdigest()[:12]


def load_existing():
    try:
        with open(DATA_PATH, "r", encoding="utf-8") as file:
            data = json.load(file)
        items = data.get("issues", []) if isinstance(data, dict) else data
        return items if isinstance(items, list) else []
    except Exception:
        return []


def fetch_items():
    request = urllib.request.Request(
        RSS_URL,
        headers={"User-Agent": "Mozilla/5.0 (compatible; EntertainmentNews/3.0)"},
    )
    with urllib.request.urlopen(request, timeout=15) as response:
        xml_bytes = response.read()
    root = ET.fromstring(xml_bytes)
    items = []
    for node in root.iter("item"):
        raw_title = node.findtext("title", default="")
        if any(keyword in raw_title for keyword in BLOCKED_KEYWORDS):
            continue
        source_node = node.find("source")
        source_text = source_node.text if source_node is not None else ""
        title, source = split_title_source(raw_title, source_text)
        url = (node.findtext("link", default="") or "").strip()
        if not title or not url:
            continue
        items.append({
            "id": make_id(title, url),
            "title": title,
            "source": source,
            "url": url,
            "published": parse_published(node.findtext("pubDate", default="")),
            "thumb_type": thumb_type(title),
            "comments": [],
        })
    return items


def merge_items(existing, fresh):
    by_key = {}
    for item in existing + fresh:
        if not isinstance(item, dict) or not item.get("title"):
            continue
        if any(keyword in item["title"] for keyword in BLOCKED_KEYWORDS):
            continue
        key = re.sub(r"\s+", " ", item["title"]).strip().lower()
        if key not in by_key:
            copied = dict(item)
            copied.setdefault("id", make_id(copied["title"], copied.get("url", "")))
            copied.setdefault("source", "원문")
            copied.setdefault("url", "#")
            copied.setdefault("published", datetime.now(KST).isoformat())
            copied.setdefault("thumb_type", thumb_type(copied["title"]))
            copied.setdefault("comments", [])
            by_key[key] = copied
        else:
            # 같은 기사면 기존 댓글을 보존하고 최신 링크·날짜만 갱신합니다.
            old = by_key[key]
            for field in ("source", "url", "published", "thumb_type"):
                if item.get(field):
                    old[field] = item[field]
    merged = list(by_key.values())
    merged.sort(key=lambda item: item.get("published", ""), reverse=True)
    return merged[:MAX_ITEMS]


def main():
    existing = load_existing()
    try:
        fresh = fetch_items()
    except Exception as error:
        print(f"RSS 수집 실패, 기존 data.json을 보존합니다: {error}", file=sys.stderr)
        return 0
    if not fresh:
        print("안전 필터를 통과한 새 기사가 없어 기존 data.json을 보존합니다.")
        return 0
    payload = {
        "updated_at": datetime.now(KST).isoformat(),
        "issues": merge_items(existing, fresh),
    }
    temp_path = DATA_PATH + ".tmp"
    with open(temp_path, "w", encoding="utf-8") as file:
        json.dump(payload, file, ensure_ascii=False, indent=2)
        file.write("\n")
    os.replace(temp_path, DATA_PATH)
    print(f"data.json 저장 완료: {len(payload['issues'])}건")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
