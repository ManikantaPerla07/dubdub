"""News fetching: live sources first, bundled dated corpus as offline fallback.

Live sources (no key required):
  * BBC section RSS feeds -- headlines + summary; only covers the last ~1 day.
  * GDELT DOC API -- free, searchable by date range; headlines + URLs only.
Optional:
  * The Guardian Open API, if GUARDIAN_API_KEY is set in the environment --
    full dated archive with body text.
Fallback:
  * data/sample_news/<date>.json -- synthetic demo corpus (see
    tools/make_sample_news.py). Used with --offline, or when a live fetch
    fails / returns too little for a requested past date. The source label is
    always recorded in the improvement log so nothing is silently faked.
Results are cached under data/news_cache/<date>.json for live fetches.
"""
import json
import os
import re
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from dataclasses import asdict, dataclass
from datetime import date, timedelta
from email.utils import parsedate_to_datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SAMPLE_DIR = ROOT / "data" / "sample_news"
CACHE_DIR = ROOT / "data" / "news_cache"

BBC_FEEDS = [
    ("sports", "https://feeds.bbci.co.uk/sport/rss.xml"),
    ("sports", "https://feeds.bbci.co.uk/sport/football/rss.xml"),
    ("sports", "https://feeds.bbci.co.uk/sport/cricket/rss.xml"),
    ("entertainment", "https://feeds.bbci.co.uk/news/entertainment_and_arts/rss.xml"),
    ("current_affairs", "https://feeds.bbci.co.uk/news/politics/rss.xml"),
    ("current_affairs", "https://feeds.bbci.co.uk/news/business/rss.xml"),
    ("current_affairs", "https://feeds.bbci.co.uk/news/technology/rss.xml"),
    ("other", "https://feeds.bbci.co.uk/news/world/rss.xml"),
]

GDELT_QUERIES = {
    "sports": '(cricket OR football OR soccer OR tennis OR olympics)',
    "entertainment": '(film OR movie OR album OR actor OR singer OR festival)',
    "current_affairs": '(parliament OR minister OR economy OR "interest rates" OR technology)',
    "other": '(science OR climate OR health OR world)',
}


@dataclass
class Article:
    title: str
    url: str
    published_date: str  # YYYY-MM-DD
    topic: str  # sports | entertainment | current_affairs | other
    body: str
    source: str = ""


def _get(url, timeout=30):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (crossword-engine assignment)"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def _strip_html(text):
    return re.sub(r"<[^>]+>", " ", text or "").strip()


# ---------------------------------------------------------------- BBC RSS
def _fetch_bbc(want_date):
    articles = []
    for topic, feed_url in BBC_FEEDS:
        try:
            root = ET.fromstring(_get(feed_url, timeout=20))
        except Exception:
            continue
        for item in root.iter("item"):
            title = _strip_html(item.findtext("title"))
            desc = _strip_html(item.findtext("description"))
            link = (item.findtext("link") or "").strip()
            pub = item.findtext("pubDate") or ""
            try:
                pdate = parsedate_to_datetime(pub).date().isoformat()
            except Exception:
                continue
            if pdate != want_date:
                continue
            if title and desc:
                articles.append(Article(title, link, pdate, topic, desc, "BBC RSS"))
    return articles


# ---------------------------------------------------------------- GDELT
def _fetch_gdelt(want_date):
    articles = []
    start = want_date.replace("-", "") + "000000"
    end = (date.fromisoformat(want_date) + timedelta(days=1)).strftime("%Y%m%d") + "000000"
    for topic, q in GDELT_QUERIES.items():
        params = {
            "query": q, "mode": "ArtList", "maxrecords": "20", "format": "json",
            "startdatetime": start, "enddatetime": end, "sort": "DateDesc",
        }
        url = "https://api.gdeltproject.org/api/v2/doc/doc?" + urllib.parse.urlencode(params)
        data = None
        for attempt in range(2):
            try:
                data = json.loads(_get(url, timeout=12))
                break
            except Exception:
                time.sleep(2 * (attempt + 1))
        if not data:
            continue
        for a in data.get("articles", []):
            title = (a.get("title") or "").strip()
            # GDELT titles often end with "| Publisher"; drop the suffix
            if " | " in title:
                title = title.rsplit(" | ", 1)[0].strip()
            link = (a.get("url") or "").strip()
            if title and link:
                articles.append(Article(title, link, want_date, topic, "", "GDELT"))
    return articles


# ---------------------------------------------------------------- Guardian (optional key)
def _fetch_guardian(want_date):
    key = os.environ.get("GUARDIAN_API_KEY", "").strip()
    if not key:
        return []
    articles = []
    section_topic = [
        ("sport", "sports"), ("film", "entertainment"), ("music", "entertainment"),
        ("culture", "entertainment"), ("politics", "current_affairs"),
        ("business", "current_affairs"), ("technology", "current_affairs"),
        ("world", "other"), ("science", "other"),
    ]
    for section, topic in section_topic:
        params = {
            "api-key": key, "section": section, "from-date": want_date, "to-date": want_date,
            "page-size": "8", "show-fields": "bodyText", "order-by": "newest",
        }
        url = "https://content.guardianapis.com/search?" + urllib.parse.urlencode(params)
        try:
            data = json.loads(_get(url, timeout=30))
        except Exception:
            continue
        for r in data.get("response", {}).get("results", []):
            body = (r.get("fields") or {}).get("bodyText", "")
            articles.append(Article(r.get("webTitle", ""), r.get("webUrl", ""), want_date,
                                    topic, _strip_html(body), "The Guardian"))
    return articles


# ---------------------------------------------------------------- bundled corpus
def bundled_dates():
    if not SAMPLE_DIR.exists():
        return []
    return sorted(p.stem for p in SAMPLE_DIR.glob("*.json"))


def _load_bundled(want_date):
    path = SAMPLE_DIR / f"{want_date}.json"
    if not path.exists():
        return []
    raw = json.loads(path.read_text(encoding="utf-8"))
    return [Article(**{k: a[k] for k in ("title", "url", "published_date", "topic", "body")},
                     source=a.get("source", "bundled-demo-corpus")) for a in raw]


def fetch_for_date(want_date, offline=False):
    """Return (articles, source_label). Tries live sources, then bundled."""
    cache = CACHE_DIR / f"{want_date}.json"
    if not offline and cache.exists():
        try:
            raw = json.loads(cache.read_text(encoding="utf-8"))
            return [Article(**a) for a in raw["articles"]], raw.get("source_label", "cache")
        except Exception:
            pass
    if offline:
        arts = _load_bundled(want_date)
        if arts:
            return arts, "bundled-demo-corpus (offline)"
        raise FileNotFoundError(
            f"No bundled news for {want_date}. Available: {bundled_dates()}")

    # BBC RSS only carries the last day or so but has body summaries, so try
    # it first for recent dates; the dated archives (Guardian if keyed, else
    # GDELT headlines) serve older dates.
    try:
        age_days = (date.today() - date.fromisoformat(want_date)).days
    except Exception:
        age_days = 99
    sources = [("BBC RSS", _fetch_bbc), ("The Guardian API", _fetch_guardian),
               ("GDELT", _fetch_gdelt)] \
        if age_days <= 1 else \
        [("The Guardian API", _fetch_guardian), ("GDELT", _fetch_gdelt),
         ("BBC RSS", _fetch_bbc)]
    for label, fn in sources:
        try:
            arts = fn(want_date)
        except Exception:
            arts = []
        if len(arts) >= 6:
            CACHE_DIR.mkdir(parents=True, exist_ok=True)
            cache.write_text(json.dumps(
                {"source_label": label, "articles": [asdict(a) for a in arts]}, indent=1),
                encoding="utf-8")
            return arts, label

    arts = _load_bundled(want_date)
    if arts:
        return arts, "bundled-demo-corpus (live fetch unavailable for this date)"
    raise RuntimeError(
        f"Could not fetch news for {want_date} from Guardian/GDELT/BBC RSS and no "
        f"bundled corpus exists for that date. Run with --offline and a bundled "
        f"date {bundled_dates()}, or check network/API key.")
