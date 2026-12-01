"""Достаём цену со страницы товара. Сначала JSON-LD (schema.org Offer), потом microdata."""
import json, os, re
import httpx

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"

def get_html(url):
    if os.environ.get("USE_PLAYWRIGHT") == "1":  # для сайтов с JS/антиботом (например DNS)
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            b = p.chromium.launch()
            pg = b.new_page(user_agent=UA, locale="ru-RU")
            pg.goto(url, wait_until="domcontentloaded", timeout=45000)
            pg.wait_for_timeout(2500)
            html = pg.content()
            b.close()
            return html
    r = httpx.get(url, headers={"User-Agent": UA, "Accept-Language": "ru-RU,ru;q=0.9"}, timeout=30, follow_redirects=True)
    r.raise_for_status()
    return r.text

def _offers(node):
    if isinstance(node, list):
        for n in node:
            yield from _offers(n)
    elif isinstance(node, dict):
        if node.get("@type") == "Offer" or ("price" in node and "priceCurrency" in node):
            yield node
        for v in node.values():
            yield from _offers(v)

def _num(x):
    return int(float(str(x).replace("\xa0", "").replace(" ", "").replace(",", ".")))

def parse(html):
    for m in re.finditer(r'<script[^>]+application/ld\+json[^>]*>(.*?)</script>', html, re.S):
        try:
            data = json.loads(m.group(1))
        except ValueError:
            continue
        for o in _offers(data):
            try:
                return _num(o["price"]), "OutOfStock" not in str(o.get("availability", ""))
            except (KeyError, ValueError):
                continue
    m = re.search(r'itemprop="price"[^>]*content="([\d.,\s\xa0]+)"', html)
    if m:
        return _num(m.group(1)), True
    return None

def fetch_price(url):
    return parse(get_html(url))
