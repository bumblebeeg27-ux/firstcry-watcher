#!/usr/bin/env python3
"""FirstCry restock watcher -> Telegram alerts.

Checks every product URL in products.json. When one changes from
"out of stock" to "in stock", sends a Telegram message with the link.

Usage:
  python3 watch.py                 # check once (used by GitHub Actions)
  python3 watch.py --loop 3        # check every 3 minutes (run on your own computer)
  python3 watch.py --check URL     # show what the script sees on one page
  python3 watch.py --test-telegram # send a test message to your phone

Needs two environment variables: TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID.
"""
import json, os, re, sys, time, html, urllib.request, urllib.parse
from pathlib import Path

HERE = Path(__file__).resolve().parent
PRODUCTS = HERE / "products.json"
STATE = HERE / "state.json"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")

OUT_WORDS = ["out of stock", "sold out", "currently unavailable", "notify me"]
IN_WORDS = ["add to cart", "buy now"]


def fetch(url):
    req = urllib.request.Request(url, headers={
        "User-Agent": UA,
        "Accept": "text/html,application/xhtml+xml",
        "Accept-Language": "en-IN,en;q=0.9",
    })
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", errors="replace")


def detect(page):
    """Return ('in' | 'out' | 'unknown', reason)."""
    # 1) Structured data, the most reliable signal when present.
    m = re.search(r'"availability"\s*:\s*"[^"]*?(InStock|OutOfStock|SoldOut|PreOrder|LimitedAvailability)"', page)
    if m:
        v = m.group(1)
        return ("in" if v in ("InStock", "LimitedAvailability", "PreOrder") else "out"), f"schema.org {v}"
    # 2) Visible text: drop scripts/styles/tags, then look for button words.
    text = re.sub(r"(?is)<(script|style|noscript)\b.*?</\1>", " ", page)
    text = html.unescape(re.sub(r"(?s)<[^>]+>", " ", text)).lower()
    text = re.sub(r"\s+", " ", text)
    out_hit = [w for w in OUT_WORDS if w in text]
    in_hit = [w for w in IN_WORDS if w in text]
    if out_hit and not in_hit:
        return "out", f"text: {out_hit}"
    if in_hit and not out_hit:
        return "in", f"text: {in_hit}"
    if in_hit and out_hit:
        # Strong "sold out" wording wins over a generic "add to cart" elsewhere on the page.
        if any(w in out_hit for w in ("out of stock", "sold out", "currently unavailable")):
            return "out", f"text: {out_hit} (also saw {in_hit})"
        return "in", f"text: {in_hit} (also saw {out_hit})"
    return "unknown", "no stock words found"


def title_of(page, fallback):
    m = re.search(r'(?is)<meta[^>]+property="og:title"[^>]+content="([^"]+)"', page) \
        or re.search(r"(?is)<title>(.*?)</title>", page)
    return html.unescape(m.group(1)).strip()[:120] if m else fallback


def telegram(msg):
    token, chat = os.environ.get("TELEGRAM_BOT_TOKEN"), os.environ.get("TELEGRAM_CHAT_ID")
    if not token or not chat:
        print("!! TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID not set; message was:\n" + msg)
        return
    data = urllib.parse.urlencode({"chat_id": chat, "text": msg,
                                   "disable_web_page_preview": "false"}).encode()
    urllib.request.urlopen(f"https://api.telegram.org/bot{token}/sendMessage", data, timeout=30).read()


def load(path, default):
    try:
        return json.loads(path.read_text())
    except (FileNotFoundError, json.JSONDecodeError):
        return default


def check_all():
    products = load(PRODUCTS, [])
    state = load(STATE, {})
    for p in products:
        url = p["url"] if isinstance(p, dict) else p
        name = p.get("name") if isinstance(p, dict) else None
        try:
            page = fetch(url)
        except Exception as e:
            print(f"[error] {url}: {e}")
            continue
        status, why = detect(page)
        name = name or title_of(page, url)
        prev = state.get(url, {}).get("status")
        print(f"[{status:7}] {name}  ({why})")
        if status == "in" and prev != "in":
            telegram(f"🚗 BACK IN STOCK on FirstCry!\n{name}\n\nBuy now: {url}")
        if status != "unknown":
            state[url] = {"status": status, "name": name, "checked": int(time.time())}
        time.sleep(2)  # be gentle with the site
    STATE.write_text(json.dumps(state, indent=2, ensure_ascii=False) + "\n")


def main():
    a = sys.argv[1:]
    if a[:1] == ["--test-telegram"]:
        telegram("✅ FirstCry watcher is connected. You'll get restock alerts here.")
        print("sent")
    elif a[:1] == ["--check"] and len(a) > 1:
        page = fetch(a[1])
        print("title :", title_of(page, "?"))
        print("status:", *detect(page))
    elif a[:1] == ["--loop"]:
        minutes = float(a[1]) if len(a) > 1 else 3
        while True:
            check_all()
            time.sleep(minutes * 60)
    else:
        check_all()


if __name__ == "__main__":
    main()
