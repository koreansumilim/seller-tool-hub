#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SellerStack Lab (seller-tool-hub) — local full verification.

Run from the project root:
    python3 tests/verify.py

What it does:
  1) Serves the project folder on a local HTTP server (random port).
  2) Drives headless Chromium (Playwright) and checks:
     - Static / SEO: lang, title, description, keywords, canonical, OpenGraph,
       Twitter, google-site-verification, robots.txt, sitemap.xml, .nojekyll,
       JSON-LD FAQPage (10 Q&A) + ItemList (6 items), on-page FAQ == JSON-LD.
     - Affiliate config: 6 link fields, CTA href/rel/target, tracked:true swap.
     - ListingPull Pro promo: copy, CTA, rel, chips, enabled:false stub.
     - Cross-links to the Etsy Fee & Profit Calculator and the root portal.
     - Comparison table: 6 rows x 4 data cells + CTA, key prices.
     - Reviews: 6 cards, pros/cons, score, source link, CTA.
     - FTC affiliate disclosure: top bar, methodology section, footer.
     - Find My Stack: 2-question gate, all 20 combinations, badges, reset, a11y.
     - Layout: desktop 1280 and mobile 390 — no horizontal overflow (initial,
       after finder, FAQ expanded), mobile table becomes cards, tap targets.
     - Stability: 0 console errors, 0 page errors, 0 failed requests, 0 external.
  3) Saves screenshots to previews/ and previews/og.png (1200×630),
     writes tests/report.json.
"""

import json
import os
import re
import socket
import subprocess
import sys
import time
import urllib.request
from datetime import datetime, timezone, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PREVIEWS = os.path.join(ROOT, "previews")
REPORT_PATH = os.path.join(HERE, "report.json")

DEPLOY_URL = "https://koreansumilim.github.io/seller-tool-hub/"
GSC_TAG = "mgAqCzNkf-Hafx-MFRhesnmiX5JUXHTx2pTtI01GIb0"
GUMROAD_URL = "https://standby76.gumroad.com/l/listingpull-pro"
ETSY_CALC_URL = "https://koreansumilim.github.io/etsy-profit-calculator/"
ROOT_PORTAL_URL = "https://koreansumilim.github.io/"

TOOLS = ["kittl", "shopify", "printify", "printful", "everbee", "beehiiv"]
TOOL_NAMES = {
    "kittl": "Kittl", "shopify": "Shopify", "printify": "Printify",
    "printful": "Printful", "everbee": "EverBee", "beehiiv": "beehiiv",
}
OFFICIAL_URLS = {
    "kittl": "https://www.kittl.com/",
    "shopify": "https://www.shopify.com/",
    "printify": "https://printify.com/",
    "printful": "https://www.printful.com/",
    "everbee": "https://www.everbee.io/",
    "beehiiv": "https://www.beehiiv.com/",
}
APPLY_URLS = {
    "kittl": "https://www.kittl.com/partners/affiliates",
    "shopify": "https://www.shopify.com/affiliates",
    "printify": "https://printify.com/affiliate/",
    "printful": "https://www.printful.com/affiliates",
    "everbee": "https://everbee.getrewardful.com/signup",
    "beehiiv": "https://www.beehiiv.com/partners",
}
# Live affiliate tracking links (Rewardful/Friends of EverBee, joined 2026-12-22).
# EverBee is the only programme switched on so far; the rest still point at the
# tool's own site until their tracking links arrive.
AFFIL_URLS = {
    "everbee": "https://www.everbee.io/?via=sumi",
}
TRACKED = set(AFFIL_URLS)
EXPECTED_URLS = dict(OFFICIAL_URLS, **AFFIL_URLS)
REL = {t: ("sponsored noopener" if t in TRACKED else "noopener") for t in TOOLS}
Q1 = ["etsy-pod", "digital", "creator", "shopify"]
Q2 = ["design", "fulfill", "research", "store", "audience"]
Q1_LABELS = {
    "etsy-pod": "Etsy POD", "digital": "Digital products",
    "creator": "Newsletter & creator", "shopify": "Shopify store",
}
Q2_LABELS = {
    "design": "Design & branding", "fulfill": "Sourcing & fulfillment",
    "research": "Research & SEO", "store": "Store & checkout",
    "audience": "Email & audience",
}
STACK_MAP = {
    "etsy-pod": {
        "design": ["kittl", "printify", "everbee"],
        "fulfill": ["printify", "printful", "kittl"],
        "research": ["everbee", "kittl", "printify"],
        "store": ["shopify", "printify", "kittl"],
        "audience": ["beehiiv", "kittl", "everbee"],
    },
    "digital": {
        "design": ["kittl", "shopify", "beehiiv"],
        "fulfill": ["shopify", "kittl", "beehiiv"],
        "research": ["everbee", "kittl", "shopify"],
        "store": ["shopify", "kittl", "beehiiv"],
        "audience": ["beehiiv", "kittl", "shopify"],
    },
    "creator": {
        "design": ["kittl", "beehiiv", "shopify"],
        "fulfill": ["beehiiv", "shopify", "kittl"],
        "research": ["everbee", "beehiiv", "kittl"],
        "store": ["shopify", "beehiiv", "kittl"],
        "audience": ["beehiiv", "kittl", "shopify"],
    },
    "shopify": {
        "design": ["kittl", "printful", "printify"],
        "fulfill": ["printful", "printify", "kittl"],
        "research": ["everbee", "kittl", "printful"],
        "store": ["shopify", "printful", "printify"],
        "audience": ["beehiiv", "shopify", "kittl"],
    },
}

BUNDLED_LIBS = "/workspace/.local/chromium-deps/root/usr/lib/x86_64-linux-gnu"
if os.path.isdir(BUNDLED_LIBS):
    cur = os.environ.get("LD_LIBRARY_PATH", "")
    if BUNDLED_LIBS not in cur:
        os.environ["LD_LIBRARY_PATH"] = BUNDLED_LIBS + (":" + cur if cur else "")

from playwright.sync_api import sync_playwright  # noqa: E402

os.makedirs(PREVIEWS, exist_ok=True)

RESULTS = []


def check(cid, name, ok, detail=""):
    ok = bool(ok)
    RESULTS.append({"id": cid, "name": name, "ok": ok, "detail": str(detail)[:400]})
    print((" [PASS] " if ok else " [FAIL] ") + cid + " — " + name + ((" :: " + str(detail)[:220]) if detail != "" else ""))
    return ok


def norm(s):
    return re.sub(r"\s+", " ", s or "").strip()


def start_server():
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    srv = subprocess.Popen(
        [sys.executable, "-m", "http.server", str(port), "--bind", "127.0.0.1", "--directory", ROOT],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    for _ in range(80):
        with socket.socket() as c:
            if c.connect_ex(("127.0.0.1", port)) == 0:
                break
        time.sleep(0.1)
    return srv, f"http://127.0.0.1:{port}/"


def overflow_info(page):
    return page.evaluate(
        """() => {
            const de = document.documentElement, win = innerWidth, off = [];
            document.querySelectorAll('body *').forEach(el => {
                const cs = getComputedStyle(el);
                if (cs.display === 'none' || cs.visibility === 'hidden') return;
                const r = el.getBoundingClientRect();
                if (r.width > 0 && (r.right > win + 1 || r.left < -1)) {
                    off.push({tag: el.tagName, cls: String(el.className).slice(0, 60), l: Math.round(r.left), r: Math.round(r.right)});
                }
            });
            return {sw: de.scrollWidth, bw: document.body.scrollWidth, win: win, offenders: off.slice(0, 8)};
        }"""
    )


def static_header(page, on):
    page.evaluate(
        """(on) => { const h = document.querySelector('.site-header'); if (h) h.style.position = on ? 'static' : ''; }""",
        on,
    )


def make_og_image(browser, path):
    html = """<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><style>
      * { box-sizing: border-box; margin: 0; padding: 0; }
      body { width: 1200px; height: 630px; overflow: hidden; font-family: Georgia, "Times New Roman", serif; background: #0F1B2D; }
      .wrap { position: relative; width: 100%; height: 100%; padding: 46px 66px; display: flex; flex-direction: column; justify-content: space-between;
        background: radial-gradient(620px 420px at 100% 0%, rgba(99,102,241,.42), transparent 68%), radial-gradient(600px 400px at 0% 100%, rgba(16,185,129,.36), transparent 68%), #0F1B2D; color: #E6ECF5; }
      .topline { display:flex; justify-content:space-between; font-family: Arial, sans-serif; font-size:16px; font-weight:800; letter-spacing:2.5px; color:#94A3B8; border-top:3px solid #34D399; border-bottom:1px solid #263A57; padding:10px 0; }
      .brand { display:flex; align-items:center; gap:14px; font-weight:700; font-size:28px; color:#fff; margin-top:20px; }
      .gridmark { width:52px; height:52px; border-radius:12px; background:#16263F; display:grid; grid-template-columns:1fr 1fr; gap:5px; padding:9px; }
      .gridmark i { display:block; border-radius:4px; }
      .gridmark i:nth-child(1), .gridmark i:nth-child(4) { background:#34D399; }
      .gridmark i:nth-child(2), .gridmark i:nth-child(3) { background:#A5B4FC; }
      .eyebrow { display:inline-block; margin-top:14px; padding:8px 18px; border-radius:999px; background:rgba(52,211,153,.14); border:1px solid rgba(52,211,153,.4); color:#6EE7B7; font-family:Arial,sans-serif; font-weight:800; font-size:18px; letter-spacing:.5px; }
      h1 { font-weight:700; font-size:72px; line-height:1.04; letter-spacing:-2.4px; color:#fff; margin-top:14px; max-width:860px; }
      h1 em { font-style:italic; color:#6EE7B7; }
      p.sub { margin-top:12px; font-size:22px; color:#B8C6DB; font-family:Arial,sans-serif; }
      .chips { display:flex; gap:10px; flex-wrap:wrap; font-family:Arial,sans-serif; margin-top:4px; }
      .chips span { font-size:18px; font-weight:800; padding:8px 16px; border-radius:12px; border:1px solid #2A3E5E; background:#14233A; color:#DCE5F2; }
      .chips span b { color:#6EE7B7; margin-left:6px; }
      .right { position:absolute; right:62px; top:150px; width:224px; background:#14233A; border:1px solid #2A3E5E; border-radius:20px; padding:22px 22px 18px; font-family:Arial,sans-serif; box-shadow:0 24px 50px -24px rgba(0,0,0,.7); transform:rotate(3deg); }
      .right small { display:block; font-size:13px; font-weight:800; letter-spacing:1.6px; color:#94A3B8; }
      .right b { display:block; font-family:Georgia,serif; font-size:44px; color:#fff; margin-top:4px; }
      .right i { display:block; font-style:normal; font-size:16px; font-weight:800; color:#6EE7B7; }
      .right ul { list-style:none; margin-top:12px; display:grid; gap:7px; font-size:15px; color:#C9D5E6; }
      .right li { display:flex; justify-content:space-between; }
      .right li span:last-child { color:#8FA3BF; }
    </style></head><body><div class="wrap">
      <div>
        <div class="topline"><span>SELLERSTACK LAB</span><span>SELLER AI &amp; SAAS COMPARISON</span><span>DEC 2026</span></div>
        <div class="brand"><span class="gridmark"><i></i><i></i><i></i><i></i></span>SellerStack Lab</div>
        <div class="eyebrow">INDEPENDENT · AFFILIATE LINKS DISCLOSED</div>
        <h1>The seller AI stack, <em>compared without the hype.</em></h1>
        <p class="sub">Kittl · Shopify · Printify · Printful · EverBee · beehiiv — prices verified Dec 21, 2026</p>
      </div>
      <div class="chips"><span>6 tools</span><span>2-question <b>Find My Stack</b></span><span>Free tiers</span><span>AI features</span><span>Pros &amp; cons</span></div>
      <div class="right"><small>AT A GLANCE</small><b>6 tools</b><i>prices verified</i>
        <ul><li><span>Kittl</span><span>$19/mo</span></li><li><span>Shopify</span><span>$39/mo</span></li><li><span>Printify</span><span>Free</span></li><li><span>Printful</span><span>$24.99/mo</span></li><li><span>EverBee</span><span>Free</span></li><li><span>beehiiv</span><span>Free</span></li></ul></div>
    </div></body></html>"""
    page = browser.new_page(viewport={"width": 1200, "height": 630}, device_scale_factor=1)
    page.set_content(html, wait_until="load")
    page.wait_for_timeout(200)
    page.screenshot(path=path)
    page.close()


# ============================================================================
# Main
# ============================================================================

def main():
    srv, base = start_server()
    errs = {"console": [], "pageerror": [], "failed": [], "external": []}

    # ------------------------------------------------------------------
    # 0. Static files (Python side)
    # ------------------------------------------------------------------
    idx_path = os.path.join(ROOT, "index.html")
    idx = open(idx_path, encoding="utf-8").read()

    check("static.lang", "<html lang=\"en\">", idx.lstrip().startswith("<!DOCTYPE html>") and '<html lang="en">' in idx)
    title_m = re.search(r"<title>(.*?)</title>", idx, re.S)
    title = norm(title_m.group(1)) if title_m else ""
    check("static.title", "English title names the site and 2026", "SellerStack Lab" in title and "2026" in title and len(title) <= 110, title)

    desc_m = re.search(r'<meta name="description" content="(.*?)">', idx)
    desc = desc_m.group(1) if desc_m else ""
    check("static.description", "meta description 120–320 chars with key tools", 120 <= len(desc) <= 320 and "Kittl" in desc and "beehiiv" in desc, f"{len(desc)} chars")

    kw_m = re.search(r'<meta name="keywords" content="(.*?)">', idx)
    check("static.keywords", "meta keywords present", bool(kw_m) and "Etsy" in kw_m.group(1))

    check("static.canonical", "canonical = deploy URL", f'<link rel="canonical" href="{DEPLOY_URL}">' in idx)
    check("static.gsc", "google-site-verification meta tag", f'name="google-site-verification" content="{GSC_TAG}"' in idx)
    check("static.og", "OG title/description/url/image 1200x630",
          'property="og:title"' in idx and 'property="og:description"' in idx and f'property="og:url" content="{DEPLOY_URL}"' in idx
          and f'property="og:image" content="{DEPLOY_URL}previews/og.png"' in idx and 'property="og:image:width" content="1200"' in idx and 'property="og:image:height" content="630"' in idx)
    check("static.twitter", "Twitter card summary_large_image + image",
          'name="twitter:card" content="summary_large_image"' in idx and f'name="twitter:image" content="{DEPLOY_URL}previews/og.png"' in idx)

    robots = open(os.path.join(ROOT, "robots.txt"), encoding="utf-8").read()
    check("static.robots", "robots.txt allows all + sitemap", "User-agent: *" in robots and "Allow: /" in robots and f"Sitemap: {DEPLOY_URL}sitemap.xml" in robots)

    sm = open(os.path.join(ROOT, "sitemap.xml"), encoding="utf-8").read()
    check("static.sitemap", "sitemap.xml has the deploy URL + lastmod 2026-12-22",
          f"<loc>{DEPLOY_URL}</loc>" in sm and "<lastmod>2026-12-22</lastmod>" in sm and sm.count("<url>") == 1)
    check("static.nojekyll", ".nojekyll exists", os.path.exists(os.path.join(ROOT, ".nojekyll")))

    # JSON-LD blocks
    lds = [json.loads(x) for x in re.findall(r'<script type="application/ld\+json">(.*?)</script>', idx, re.S)]
    faq_ld = next((d for d in lds if d.get("@type") == "FAQPage"), None)
    list_ld = next((d for d in lds if d.get("@type") == "ItemList"), None)
    check("jsonld.faq", "FAQPage JSON-LD with 10 Q&A", faq_ld is not None and len(faq_ld.get("mainEntity", [])) == 10,
          len(faq_ld.get("mainEntity", [])) if faq_ld else "missing")
    check("jsonld.itemlist", "ItemList JSON-LD with 6 tools in order",
          list_ld is not None and list_ld.get("numberOfItems") == 6
          and [i.get("name") for i in list_ld["itemListElement"]] == [TOOL_NAMES[t] for t in TOOLS]
          and [i.get("url") for i in list_ld["itemListElement"]] == [OFFICIAL_URLS[t] for t in TOOLS])

    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": 1280, "height": 900})
        page = ctx.new_page()
        page.on("console", lambda m: errs["console"].append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: errs["pageerror"].append(str(e)))
        page.on("requestfailed", lambda r: errs["failed"].append(r.url))
        page.on("request", lambda r: errs["external"].append(r.url) if not (r.url.startswith(base) or r.url.startswith("data:") or r.url.startswith("blob:")) and "goatcounter" not in r.url and "gc.zgo.at" not in r.url else None)
        page.goto(base, wait_until="load")
        page.wait_for_timeout(400)

        # ------------------------------------------------------------------
        # 1. On-page FAQ vs JSON-LD
        # ------------------------------------------------------------------
        faq_dom = page.evaluate("""() => Array.from(document.querySelectorAll('.faq-item')).map(d => ({
            q: (d.querySelector('summary') || {}).textContent || '',
            a: (d.querySelector('p') || {}).textContent || ''
        }))""")
        check("faq.count", "On-page FAQ has 10 items", len(faq_dom) == 10, len(faq_dom))
        ld_qa = [(norm(x["name"]), norm(x["acceptedAnswer"]["text"])) for x in faq_ld["mainEntity"]] if faq_ld else []
        dom_qa = [(norm(x["q"]), norm(x["a"])) for x in faq_dom]
        check("faq.match.ld", "On-page FAQ questions and answers match FAQPage JSON-LD verbatim", ld_qa == dom_qa,
              [(i, a[0][:40], b[0][:40]) for i, (a, b) in enumerate(zip(ld_qa, dom_qa)) if a != b][:3])

        # ------------------------------------------------------------------
        # 2. Config + affiliate links
        # ------------------------------------------------------------------
        cfg = page.evaluate("() => window.SELLERSTACK_CONFIG")
        al = cfg.get("affiliateLinks", {})
        check("config.keys", "config.js defines 6 affiliate link fields", list(al.keys()) == TOOLS, list(al.keys()))
        ok_urls = all(al[t].get("url") == EXPECTED_URLS[t] for t in TOOLS)
        ok_apply = all(al[t].get("applyUrl") == APPLY_URLS[t] for t in TOOLS)
        check("config.defaults", "Urls = official tool sites except the live EverBee tracking link; applyUrl = each affiliate program page", ok_urls and ok_apply,
              [(t, al[t].get("url")) for t in TOOLS if al[t].get("url") != EXPECTED_URLS[t]] or [(t, al[t].get("applyUrl")) for t in TOOLS if al[t].get("applyUrl") != APPLY_URLS[t]])
        check("config.tracked", "Only EverBee has tracked:true (Rewardful link live); the other 5 stay tracked:false",
              all((al[t].get("tracked") is True) == (t in TRACKED) for t in TOOLS),
              {t: al[t].get("tracked") for t in TOOLS})
        check("config.everbee.link", "EverBee tracking link is the issued Rewardful personal link (?via=sumi)",
              al["everbee"].get("url") == "https://www.everbee.io/?via=sumi", al["everbee"].get("url"))

        aff_nodes = page.evaluate("""() => Array.from(document.querySelectorAll('a[data-aff]')).map(a => ({
            id: a.getAttribute('data-aff'), href: a.getAttribute('href'), rel: a.getAttribute('rel'), target: a.getAttribute('target')
        }))""")
        check("aff.count", "CTAs: 6 in table + 6 in reviews = 12 data-aff links (before quiz)", len(aff_nodes) == 12, len(aff_nodes))
        check("aff.hrefs", "Every data-aff href equals its config url (EverBee = tracking link)",
              all(n["href"] == EXPECTED_URLS[n["id"]] for n in aff_nodes),
              [(n["id"], n["href"]) for n in aff_nodes if n["href"] != EXPECTED_URLS[n["id"]]][:3])
        check("aff.rel", "EverBee CTAs carry rel=\"sponsored noopener\"; the untracked 5 keep rel=\"noopener\"",
              all(n["rel"] == REL[n["id"]] for n in aff_nodes),
              sorted({(n["id"], n["rel"]) for n in aff_nodes}))
        everbee_nodes = [n for n in aff_nodes if n["id"] == "everbee"]
        check("aff.everbee.exact", "Both EverBee CTAs (table + review) point at https://www.everbee.io/?via=sumi",
              len(everbee_nodes) == 2 and all(n["href"] == "https://www.everbee.io/?via=sumi" and n["rel"] == "sponsored noopener" and n["target"] == "_blank" for n in everbee_nodes),
              everbee_nodes)
        check("aff.target", "All affiliate CTAs open in a new tab", all(n["target"] == "_blank" for n in aff_nodes))
        ids_covered = sorted({n["id"] for n in aff_nodes})
        check("aff.coverage", "All 6 tools have CTAs in both table and reviews",
              all(sum(1 for n in aff_nodes if n["id"] == t) == 2 for t in TOOLS), ids_covered)

        # Swap test: paste a tracking URL -> rel becomes sponsored + href updates
        swapped = page.evaluate("""() => {
            const c = window.SELLERSTACK_CONFIG.affiliateLinks.kittl;
            c.url = 'https://track.example.com/k?aff=sellerstack'; c.tracked = true;
            window.SellerStack.applyAffiliateLinks();
            const k = Array.from(document.querySelectorAll('a[data-aff="kittl"]')).map(a => [a.getAttribute('href'), a.getAttribute('rel'), a.getAttribute('data-tracked')]);
            const p = document.querySelector('a[data-aff="printify"]');
            return {kittl: k, printify: [p.getAttribute('href'), p.getAttribute('rel'), p.getAttribute('data-tracked')]};
        }""")
        check("aff.swap.kittl", "Swap test: tracked:true switches Kittl CTAs to the new URL with rel=\"sponsored noopener\"",
              len(swapped["kittl"]) == 2 and all(x == ["https://track.example.com/k?aff=sellerstack", "sponsored noopener", "true"] for x in swapped["kittl"]), swapped["kittl"])
        check("aff.swap.other", "Swap test: other tools stay unchanged (noopener, original URL)",
              swapped["printify"] == [OFFICIAL_URLS["printify"], "noopener", "false"], swapped["printify"])
        # restore via reload
        page.reload(wait_until="load")
        page.wait_for_timeout(350)
        restored = page.evaluate("""() => { const a = document.querySelector('a[data-aff="kittl"]'); return [a.getAttribute('href'), a.getAttribute('rel')]; }""")
        check("aff.restore", "Reload restores default Kittl URL + rel noopener", restored == [OFFICIAL_URLS["kittl"], "noopener"], restored)

        # ------------------------------------------------------------------
        # 3. ListingPull Pro promo card + cross-links
        # ------------------------------------------------------------------
        lp = page.evaluate("""() => { const b = document.getElementById('listingpull-banner'); const c = document.getElementById('listingpull-cta');
            return {state: b.getAttribute('data-state'), hidden: b.hidden, visible: b.offsetParent !== null,
                    href: c.getAttribute('href'), rel: c.getAttribute('rel'), target: c.getAttribute('target'), label: c.textContent.trim(),
                    badge: document.getElementById('listingpull-badge').textContent.trim(),
                    title: document.getElementById('listingpull-title').textContent.trim(),
                    desc: document.getElementById('listingpull-desc').textContent.trim(),
                    chips: Array.from(document.querySelectorAll('#listingpull-chips li')).map(x => x.textContent.trim()),
                    price: document.getElementById('listingpull-price').textContent.trim(),
                    note: document.getElementById('listingpull-note').textContent.trim()}; }""")
        check("lp.active", "ListingPull banner active and visible", lp["state"] == "active" and lp["visible"] and not lp["hidden"], lp["state"])
        check("lp.href", "ListingPull CTA → Gumroad $9.99 product, new tab, rel noopener sponsored",
              lp["href"] == GUMROAD_URL and lp["target"] == "_blank" and "noopener" in lp["rel"] and "sponsored" in lp["rel"], lp["href"])
        check("lp.copy", "ListingPull price/label/copy/chips match the brief",
              lp["price"] == "$9.99" and "Get ListingPull Pro ($9.99)" in lp["label"] and "13 hidden SEO tags" in lp["desc"] and len(lp["chips"]) == 5 and "Etsy competitors" in lp["title"],
              lp["label"])
        check("lp.note", "ListingPull note (one-time, lifetime)", "One-time payment" in lp["note"] and "Lifetime license" in lp["note"])

        off_state = page.evaluate("""() => {
            window.SELLERSTACK_CONFIG.listingPull.enabled = false; window.SellerStack.applyListingPull();
            const b = document.getElementById('listingpull-banner'); const a = {state: b.getAttribute('data-state'), hidden: b.hidden};
            window.SELLERSTACK_CONFIG.listingPull.enabled = true; window.SellerStack.applyListingPull();
            const c = {state: b.getAttribute('data-state'), hidden: b.hidden};
            return {off: a, on: c};
        }""")
        check("lp.toggle", "enabled:false hides the banner; enabled:true brings it back",
              off_state["off"] == {"state": "off", "hidden": True} and off_state["on"] == {"state": "active", "hidden": False}, off_state)

        cross = page.evaluate("""() => Array.from(document.querySelectorAll('a[data-cross]')).map(a => [a.getAttribute('data-cross'), a.getAttribute('href')])""")
        check("cross.etsy", "Cross-link to the Etsy Fee & Profit Calculator (2 places)",
              sum(1 for k, h in cross if k == "etsyCalc" and h == ETSY_CALC_URL) == 2, cross)
        check("cross.portal", "Cross-link to the root portal (koreansumilim.github.io)",
              any(k == "rootPortal" and h == ROOT_PORTAL_URL for k, h in cross), cross)

        # ------------------------------------------------------------------
        # 4. Comparison table
        # ------------------------------------------------------------------
        rows = page.evaluate("""() => Array.from(document.querySelectorAll('#compare-table tbody tr')).map(tr => ({
            tool: tr.getAttribute('data-tool'),
            name: (tr.querySelector('th') || {}).textContent.trim(),
            labels: Array.from(tr.querySelectorAll('td')).map(td => td.getAttribute('data-label')),
            price: (tr.querySelector('td[data-label="Monthly price"]') || {}).textContent.trim(),
            free: (tr.querySelector('td[data-label="Free tier"]') || {}).textContent.trim(),
            ai: (tr.querySelector('td[data-label="Key AI feature"]') || {}).textContent.trim(),
            cta: (tr.querySelector('td.t-cta a[data-aff]') || {}).getAttribute ? tr.querySelector('td.t-cta a[data-aff]').getAttribute('data-aff') : null
        }))""")
        check("table.rows", "Comparison table has 6 rows in tool order", [r["tool"] for r in rows] == TOOLS, [r["tool"] for r in rows])
        check("table.columns", "Each row has Free tier / Monthly price / Best for / Key AI feature + CTA",
              all(r["labels"] == ["Free tier", "Monthly price", "Best for", "Key AI feature", None] and r["cta"] == r["tool"] for r in rows),
              rows[0]["labels"] if rows else None)
        price_expect = {"kittl": "$19/mo", "shopify": "$39/mo", "printify": "$39/mo", "printful": "$24.99/mo", "everbee": "$39/mo", "beehiiv": "$59/mo"}
        check("table.prices", "Monthly prices match the verified Dec 2026 prices",
              all(price_expect[r["tool"]] in r["price"] for r in rows), {r["tool"]: r["price"][:24] for r in rows})
        check("table.ai", "Every tool has a non-empty key AI feature cell", all(len(r["ai"]) > 12 for r in rows))

        # ------------------------------------------------------------------
        # 5. Reviews
        # ------------------------------------------------------------------
        reviews = page.evaluate("""() => Array.from(document.querySelectorAll('.review-card')).map(c => ({
            id: c.id, tool: c.getAttribute('data-review'),
            h3: (c.querySelector('h3') || {}).textContent || '',
            verdict: (c.querySelector('.verdict') || {}).textContent || '',
            body: (c.querySelector('.review-body') || {}).textContent || '',
            pros: c.querySelectorAll('.pc.pros li').length, cons: c.querySelectorAll('.pc.cons li').length,
            score: (c.querySelector('.score strong') || {}).textContent || '',
            src: (c.querySelector('.review-src') || {}).href || '',
            aff: (c.querySelector('a[data-aff]') || {}).getAttribute ? c.querySelector('a[data-aff]').getAttribute('data-aff') : null
        }))""")
        check("reviews.count", "6 individual review cards", len(reviews) == 6 and [r["tool"] for r in reviews] == TOOLS, [r["tool"] for r in reviews])
        check("reviews.structure", "Each review has ≥3 pros, ≥3 cons, a score, a source link and a matching CTA",
              all(r["id"] == "review-" + r["tool"] and r["pros"] >= 3 and r["cons"] >= 3 and r["score"] and r["src"].startswith("https://") and r["aff"] == r["tool"] for r in reviews),
              [(r["tool"], r["pros"], r["cons"]) for r in reviews])
        check("reviews.names", "Review headings show the exact tool names",
              [norm(r["h3"]) for r in reviews] == [TOOL_NAMES[t] for t in TOOLS], [r["h3"] for r in reviews])

        # ------------------------------------------------------------------
        # 6. FTC disclosure
        # ------------------------------------------------------------------
        disc = page.evaluate("""() => ({
            bar: document.querySelector('.disclosure-bar').textContent,
            section: document.getElementById('disclosure').textContent,
            footer: document.querySelector('.site-footer').textContent,
            notes: document.querySelectorAll('.table-note').length
        })""")
        check("disclosure.bar", "Top bar states \"This page may contain affiliate links\" with a link to the full disclosure",
              "This page may contain affiliate links" in disc["bar"] and "#disclosure" in page.inner_html(".disclosure-bar"))
        check("disclosure.section", "Methodology section carries the FTC affiliate disclosure", "FTC affiliate disclosure" in disc["section"] and "commission" in disc["section"].lower())
        check("disclosure.footer", "Footer repeats the affiliate disclosure", "affiliate links" in disc["footer"].lower() and "commission" in disc["footer"].lower())

        # ------------------------------------------------------------------
        # 7. Find My Stack — initial state
        # ------------------------------------------------------------------
        init = page.evaluate("""() => ({
            q2disabled: document.getElementById('q2-block').hasAttribute('disabled'),
            resultHidden: document.getElementById('finder-result').hidden,
            opts: document.querySelectorAll('#quiz .opt').length,
            pressed: document.querySelectorAll('#quiz .opt[aria-pressed="true"]').length
        })""")
        check("finder.initial", "Before answering: Q2 disabled, result hidden, 9 options, none pressed",
              init == {"q2disabled": True, "resultHidden": True, "opts": 9, "pressed": 0}, init)

        page.click('button[data-q="1"][data-value="etsy-pod"]')
        after_q1 = page.evaluate("""() => ({
            q2disabled: document.getElementById('q2-block').hasAttribute('disabled'),
            resultHidden: document.getElementById('finder-result').hidden,
            p1: document.querySelectorAll('button[data-q="1"][aria-pressed="true"]').length,
            val: (document.querySelector('button[data-q="1"][aria-pressed="true"]') || {}).getAttribute ? document.querySelector('button[data-q="1"][aria-pressed="true"]').getAttribute('data-value') : null
        })""")
        check("finder.q1", "Answering Q1 enables Q2 and keeps the result hidden until Q2 is answered",
              after_q1 == {"q2disabled": False, "resultHidden": True, "p1": 1, "val": "etsy-pod"}, after_q1)

        page.click('button[data-q="2"][data-value="design"]')
        page.wait_for_timeout(150)
        res = page.evaluate("""() => ({
            hidden: document.getElementById('finder-result').hidden,
            title: (document.getElementById('finder-result-title') || {}).textContent || '',
            tools: Array.from(document.querySelectorAll('.stack-item')).map(li => li.getAttribute('data-stack-tool')),
            top: (document.querySelector('.stack-item.is-top') || {}).getAttribute ? document.querySelector('.stack-item.is-top').getAttribute('data-stack-tool') : null,
            badges: Array.from(document.querySelectorAll('.stack-badge')).map(b => b.textContent.trim()),
            links: Array.from(document.querySelectorAll('.stack-item a[data-aff]')).map(a => [a.getAttribute('data-aff'), a.getAttribute('href'), a.getAttribute('rel')]),
            reviewLinks: Array.from(document.querySelectorAll('.stack-review')).map(a => a.getAttribute('href')),
            reset: !!document.getElementById('finder-reset')
        })""")
        check("finder.result", "Q1 Etsy POD + Q2 Design & branding → result shown with Kittl/Printify/EverBee",
              (not res["hidden"]) and res["title"] == "Etsy POD · Design & branding first"
              and res["tools"] == ["kittl", "printify", "everbee"] and res["top"] == "kittl", res["title"])
        check("finder.badges", "Stack items carry Best match / Strong second / Nice add-on badges",
              res["badges"] == ["Best match", "Strong second", "Nice add-on"], res["badges"])
        check("finder.links", "Finder CTAs use config URLs with the right rel; review links jump to each review",
              all(t in TOOLS and h == EXPECTED_URLS[t] and rel == REL[t] for t, h, rel in res["links"])
              and len(res["links"]) == 3 and res["reviewLinks"] == ["#review-kittl", "#review-printify", "#review-everbee"]
              and res["reset"], res["links"][:1])

        # ------------------------------------------------------------------
        # 8. All 20 combinations
        # ------------------------------------------------------------------
        combo_bad = []
        for a in Q1:
            page.click(f'button[data-q="1"][data-value="{a}"]')
            page.wait_for_timeout(30)
            for b in Q2:
                page.click(f'button[data-q="2"][data-value="{b}"]')
                page.wait_for_timeout(30)
                got = page.evaluate("""() => ({
                    title: (document.getElementById('finder-result-title') || {}).textContent || '',
                    tools: Array.from(document.querySelectorAll('.stack-item')).map(li => li.getAttribute('data-stack-tool'))
                })""")
                want_title = f"{Q1_LABELS[a]} · {Q2_LABELS[b]} first"
                if got["title"] != want_title or got["tools"] != STACK_MAP[a][b]:
                    combo_bad.append((a, b, got, want_title, STACK_MAP[a][b]))
        check("finder.all20", "All 20 answer combinations produce the expected 3-tool stack and title", not combo_bad, combo_bad[:2])

        # Changing Q1 keeps the flow working and updates the title
        page.click('button[data-q="1"][data-value="shopify"]')
        page.wait_for_timeout(60)
        changed = page.evaluate("""() => ({
            title: (document.getElementById('finder-result-title') || {}).textContent || '',
            p1: Array.from(document.querySelectorAll('button[data-q="1"][aria-pressed="true"]')).map(x => x.getAttribute('data-value')),
            p2: Array.from(document.querySelectorAll('button[data-q="2"][aria-pressed="true"]')).map(x => x.getAttribute('data-value'))
        })""")
        check("finder.change.q1", "Changing Q1 re-renders the result for the new seller type (single pressed per group)",
              changed["title"] == "Shopify store · Email & audience first" and changed["p1"] == ["shopify"] and changed["p2"] == ["audience"], changed)

        # Reset
        page.click("#finder-reset")
        page.wait_for_timeout(120)
        after_reset = page.evaluate("""() => ({
            q2disabled: document.getElementById('q2-block').hasAttribute('disabled'),
            resultHidden: document.getElementById('finder-result').hidden,
            pressed: document.querySelectorAll('#quiz .opt[aria-pressed="true"]').length,
            stacks: document.querySelectorAll('.stack-item').length
        })""")
        check("finder.reset", "Start over clears both answers, disables Q2 and hides the result",
              after_reset == {"q2disabled": True, "resultHidden": True, "pressed": 0, "stacks": 0}, after_reset)

        # ------------------------------------------------------------------
        # 9. Layout — desktop 1280
        # ------------------------------------------------------------------
        static_header(page, True)
        page.evaluate("() => window.scrollTo(0, 0)")
        page.wait_for_timeout(120)
        page.screenshot(path=os.path.join(PREVIEWS, "landing.png"))
        ov = overflow_info(page)
        check("layout.desktop", "Desktop 1280 (initial): no horizontal overflow", ov["sw"] <= 1280 and ov["win"] == 1280 and not ov["offenders"], ov)

        # finder state + screenshots
        page.click('button[data-q="1"][data-value="etsy-pod"]')
        page.click('button[data-q="2"][data-value="design"]')
        page.wait_for_timeout(150)
        page.locator("#finder").scroll_into_view_if_needed()
        page.wait_for_timeout(120)
        page.screenshot(path=os.path.join(PREVIEWS, "finder.png"))
        ov2 = overflow_info(page)
        check("layout.desktop.finder", "Desktop 1280 (finder result): no horizontal overflow", ov2["sw"] <= 1280 and not ov2["offenders"], ov2)

        page.locator("#compare").scroll_into_view_if_needed()
        page.wait_for_timeout(120)
        page.screenshot(path=os.path.join(PREVIEWS, "compare.png"))
        page.locator(".promo").scroll_into_view_if_needed()
        page.wait_for_timeout(120)
        page.screenshot(path=os.path.join(PREVIEWS, "banner.png"))
        page.locator("#reviews").scroll_into_view_if_needed()
        page.wait_for_timeout(120)
        page.screenshot(path=os.path.join(PREVIEWS, "reviews.png"))

        page.evaluate("() => document.querySelectorAll('.faq-item').forEach(d => d.open = true)")
        page.wait_for_timeout(120)
        ov3 = overflow_info(page)
        check("layout.desktop.faq", "Desktop 1280 (FAQ all open): no horizontal overflow", ov3["sw"] <= 1280 and not ov3["offenders"], ov3)

        # ------------------------------------------------------------------
        # 10. Layout — mobile 390
        # ------------------------------------------------------------------
        mctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
        mp = mctx.new_page()
        mp.on("console", lambda m: errs["console"].append("mobile: " + m.text) if m.type == "error" else None)
        mp.on("pageerror", lambda e: errs["pageerror"].append("mobile: " + str(e)))
        mp.on("requestfailed", lambda r: errs["failed"].append("mobile: " + r.url))
        mp.on("request", lambda r: errs["external"].append("mobile: " + r.url) if not (r.url.startswith(base) or r.url.startswith("data:") or r.url.startswith("blob:")) and "goatcounter" not in r.url and "gc.zgo.at" not in r.url else None)
        mp.goto(base, wait_until="load")
        mp.wait_for_timeout(400)
        static_header(mp, True)
        mp.screenshot(path=os.path.join(PREVIEWS, "mobile_landing.png"))
        ovm = overflow_info(mp)
        check("layout.mobile", "Mobile 390 (initial): no horizontal overflow", ovm["sw"] <= 390 and ovm["win"] == 390 and not ovm["offenders"], ovm)

        mtable = mp.evaluate("""() => {
            const thead = document.querySelector('#compare-table thead');
            const tr = document.querySelector('#compare-table tbody tr');
            const td = tr.querySelector('td[data-label="Best for"]');
            const before = getComputedStyle(td, '::before').content;
            return {thead: getComputedStyle(thead).display, tr: getComputedStyle(tr).display, before: before, label: td.getAttribute('data-label')};
        }""")
        check("layout.mobile.table", "Mobile: comparison table becomes stacked cards with data-label headings",
              mtable["thead"] == "none" and mtable["tr"] == "block" and "Best for" in mtable["before"], mtable)

        mp.locator("#compare").scroll_into_view_if_needed()
        mp.wait_for_timeout(120)
        mp.screenshot(path=os.path.join(PREVIEWS, "mobile_compare.png"))

        mp.click('button[data-q="1"][data-value="etsy-pod"]')
        mp.click('button[data-q="2"][data-value="design"]')
        mp.wait_for_timeout(150)
        mp.locator("#finder-result").scroll_into_view_if_needed()
        mp.wait_for_timeout(120)
        mp.screenshot(path=os.path.join(PREVIEWS, "mobile_finder.png"))
        ovf = overflow_info(mp)
        check("layout.mobile.finder", "Mobile 390 (finder result): no horizontal overflow", ovf["sw"] <= 390 and not ovf["offenders"], ovf)

        sizes = mp.evaluate("""() => ['#quiz .opt', '.stack-item .btn', '.btn-primary', '#listingpull-cta'].map(sel => {
            const els = Array.from(document.querySelectorAll(sel));
            return [sel, els.length, els.length ? Math.round(Math.min(...els.map(e => e.getBoundingClientRect().height))) : 0];
        })""")
        check("layout.mobile.targets", "Mobile: key controls are at least 40px tall", all(n > 0 and h >= 40 for _, n, h in sizes), sizes)

        mp.evaluate("() => document.querySelectorAll('.faq-item').forEach(d => d.open = true)")
        mp.wait_for_timeout(120)
        ovm2 = overflow_info(mp)
        check("layout.mobile.faq", "Mobile 390 (FAQ all open): no horizontal overflow", ovm2["sw"] <= 390 and not ovm2["offenders"], ovm2)
        mctx.close()
        ctx.close()

        # ------------------------------------------------------------------
        # 11. OG image
        # ------------------------------------------------------------------
        og_path = os.path.join(PREVIEWS, "og.png")
        make_og_image(browser, og_path)
        try:
            from PIL import Image
            im = Image.open(og_path)
            og_ok = im.size == (1200, 630)
            og_detail = f"{im.size} {os.path.getsize(og_path)}b"
        except Exception as e:  # pragma: no cover
            og_ok = os.path.exists(og_path) and os.path.getsize(og_path) > 10000
            og_detail = str(e)
        check("preview.og", "previews/og.png generated at 1200×630", og_ok, og_detail)

        browser.close()

    srv.terminate()

    # ------------------------------------------------------------------
    # 12. Stability & preview files
    # ------------------------------------------------------------------
    check("stability.console", "0 console errors (desktop + mobile)", len(errs["console"]) == 0, errs["console"][:5])
    check("stability.pageerror", "0 uncaught page errors", len(errs["pageerror"]) == 0, errs["pageerror"][:5])
    check("stability.failed", "0 failed resource requests", len(errs["failed"]) == 0, errs["failed"][:5])
    check("stability.external", "0 external network requests (100% self-contained)", len(errs["external"]) == 0, errs["external"][:5])

    expected_previews = ["landing.png", "finder.png", "compare.png", "banner.png", "reviews.png", "mobile_landing.png", "mobile_compare.png", "mobile_finder.png", "og.png"]
    missing = [f for f in expected_previews if not (os.path.exists(os.path.join(PREVIEWS, f)) and os.path.getsize(os.path.join(PREVIEWS, f)) > 2000)]
    check("preview.files", "All preview screenshots saved", not missing, missing)

    passed = sum(1 for r in RESULTS if r["ok"])
    failed = len(RESULTS) - passed
    kst = timezone(timedelta(hours=9))
    report = {
        "checked_at": datetime.now(kst).isoformat(),
        "url": DEPLOY_URL,
        "passed": passed,
        "failed": failed,
        "total": len(RESULTS),
        "errors": errs,
        "results": RESULTS,
    }
    with open(REPORT_PATH, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print(f"\nLOCAL RESULT: {passed}/{len(RESULTS)} passed · {failed} failed")
    sys.exit(0 if failed == 0 else 1)


if __name__ == "__main__":
    main()
