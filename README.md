# SellerStack Lab — seller-tool-hub

English B2B / seller AI & SaaS comparison portal, 100% static (HTML/CSS/JS, zero server, zero external requests), published with GitHub Pages at:

**https://koreansumilim.github.io/seller-tool-hub/**

## What's inside

| File | Purpose |
| --- | --- |
| `index.html` | All page content: hero, 2-question **Find My Stack** quiz, comparison table, cross-links + **ListingPull Pro ($9.99)** promo, 6 mini-reviews, FTC disclosure, 10-question FAQ, JSON-LD (`FAQPage` + `ItemList`) |
| `styles.css` | Crisp slate / ivory + emerald / indigo editorial theme (mobile 390 → desktop 1280) |
| `app.js` | Applies `config.js` links, builds the Find My Stack result, wires the promo card |
| `config.js` | **The only file to edit for affiliate links** — 6 `url` fields + `tracked` flags |
| `previews/og.png` | 1200×630 Open Graph image |
| `robots.txt`, `sitemap.xml`, `.nojekyll` | SEO + GitHub Pages |
| `tests/verify.py` | 65-check local Playwright suite (also writes `tests/report.json`) |
| `RESEARCH-affiliates.md` | Verified 2026 affiliate-program terms for South Korea individuals |

## Affiliate links: what is live

**EverBee is live** — Friends of EverBee (Rewardful), joined 2026-12-22: **30% recurring for 12 months**, 180-day cookie, paid monthly by PayPal to `standb2me@naver.com`. Personal tracking link: `https://www.everbee.io/?via=sumi`. Its config entry has `tracked: true`, so all three EverBee CTA spots (comparison table, review card, Find My Stack result) point at that link with `rel="sponsored noopener"`.

The other 5 programmes still have `tracked: false` and point at the tool's own site — no affiliate claim is made for them.

## Add another tracking link in 10 seconds

Open `config.js`:

```js
affiliateLinks: {
  kittl:    { url: 'https://www.kittl.com/',    applyUrl: 'https://www.kittl.com/partners/affiliates',    tracked: false },
  shopify:  { url: 'https://www.shopify.com/',  applyUrl: 'https://www.shopify.com/affiliates',           tracked: false },
  printify: { url: 'https://printify.com/',     applyUrl: 'https://printify.com/affiliate/',              tracked: false },
  printful: { url: 'https://www.printful.com/', applyUrl: 'https://www.printful.com/affiliates',         tracked: false },
  everbee:  { url: 'https://www.everbee.io/?via=sumi', applyUrl: 'https://everbee.getrewardful.com/signup', tracked: true },
  beehiiv:  { url: 'https://www.beehiiv.com/',  applyUrl: 'https://www.beehiiv.com/partners',             tracked: false }
}
```

1. Replace `url` for that tool with your tracking link.
2. Set `tracked: true`.
3. Commit + push — every CTA (table, review, quiz result) switches to the new URL with `rel="sponsored noopener"`.

`applyUrl` is the programme's sign-up page for you (not shown on the page).

## The 6 tools (prices verified 2026-12-21)

| Tool | Free tier | Paid from | Key AI feature | Join the affiliate program |
| --- | --- | --- | --- | --- |
| Kittl | Free — personal use only | Pro $19/mo ($14/mo yearly) | AI image generation, text effects & Flows | https://www.kittl.com/partners/affiliates (30%→50%, first 3 monthly payments or first annual) |
| Shopify | None — 3-day trial, $1/mo ×3 | Basic $39/mo ($29/mo yearly) | Sidekick commerce AI + AI store builder | https://www.shopify.com/affiliates ($150 or $25 one-time bounty, 30-day cookie) |
| Printify | Free — 5 stores, 25 AI credits | Premium $39/mo ($24.99/mo yearly) | AI Studio (AI mockups & design) | https://printify.com/affiliate/ (5% for 12 months, 90-day cookie) |
| Printful | Free — 631 products | Growth $24.99/mo | AI mockups + AI Smart Image | https://www.printful.com/affiliates (10% for 12 months + $25 Growth bonus) |
| EverBee | Hobby $0 — analytics + 10 keywords | Growth $39/mo ($24.99/mo yearly) | AI Actions + MCP | https://www.everbee.io/affiliates (30% for 12 months, 180-day cookie) |
| beehiiv | Free — up to 2,500 subs | Lite $59/mo ($49/mo yearly) | AI credits + beehiiv MCP | https://www.beehiiv.com/partners (50% for 12 months, 60-day cookie) |

See `RESEARCH-affiliates.md` for payout methods for South Korea individuals, programme gotchas and the tools we excluded (Alura, Carrd, Gumroad, and the winding-down Lemon Squeezy).

## Verify locally

```bash
cd projects/seller-tool-hub
python3 tests/verify.py     # 65/65 checks, writes tests/report.json and previews/*.png
```

## SEO

- `<title>`, `<meta description>`, canonical, OpenGraph, Twitter card, `og.png` 1200×630
- JSON-LD: `FAQPage` (10 Q&A, verbatim match with the visible FAQ) + `ItemList` (6 tools)
- `google-site-verification: mgAqCzNkf-Hafx-MFRhesnmiX5JUXHTx2pTtI01GIb0`
- `robots.txt` → `sitemap.xml`

## Cross-links

- Etsy Fee & Profit Calculator — https://koreansumilim.github.io/etsy-profit-calculator/
- ListingPull Pro ($9.99) — https://standby76.gumroad.com/l/listingpull-pro
- Root portal — https://koreansumilim.github.io/
