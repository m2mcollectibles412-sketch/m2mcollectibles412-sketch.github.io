#!/usr/bin/env python3
"""Builds the M2M Collectibles static site.

Source: src/**/*.html  (front matter lines "key: value", then a line "---", then the page body HTML)
Output: docs/  (plain HTML, served by GitHub Pages from the main branch /docs folder)

Run:  python3 -I tools/build.py
"""
import datetime
import hashlib
import html
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
OUT = ROOT / "docs"
DOMAIN = "https://m2mcollectibles.com"

# ---- Settings Mark can change -------------------------------------------
GA_ID = ""            # Google Analytics 4 measurement ID, e.g. "G-ABC123". Empty = no analytics.
# Forms go through Web3Forms, which emails each submission to support@m2mcollectibles.com.
# The access key is public by design (it sits in the page code); it only lets forms send to that inbox.
FORM_ACTION = "https://api.web3forms.com/submit"
SIGNUP_ACTION = FORM_ACTION
FORM_KEY = "4d0e141e-6127-4bf7-bfe3-457f39cb428e"
FORM_SERVICE_NAME = "Web3Forms"
# Write the CNAME file (m2mcollectibles.com) only once the domain is ready to move.
# While False, the site previews at the github.io address without redirecting to the old Shopify site.
DOMAIN_LIVE = True
TCGBULK = "https://app.tcgbulk.com/buyer/m2m-collectibles?utm_source=website"
TCGBULK_SINGLES = "https://app.tcgbulk.com/buyer/m2m-collectibles?tab=singles&view=grid&utm_source=website"
# --------------------------------------------------------------------------

NAV = [
    ("Sell Your Cards", [
        ("Sell Your Singles", "/pages/sell-singles"),
        ("Sell Your Bulk", "/pages/sell-bulk"),
        ("Sell Your Sealed", "/pages/sell-sealed"),
        ("Sell Pokémon Cards", "/pages/sell-pokemon-cards-pittsburgh"),
        ("Sell Magic Cards", "/pages/sell-magic-cards-pittsburgh"),
        ("Sell One Piece Cards", "/pages/sell-one-piece-cards-pittsburgh"),
        ("Sell Lorcana Cards", "/pages/sell-lorcana-cards-pittsburgh"),
    ]),
    ("How It Works", "/pages/how-it-works"),
    ("Selling Guides", "/blogs/news"),
    ("Shop Our Stores", "/pages/buy-from-us"),
    ("About Us", "/pages/about-us"),
    ("Contact", "/pages/contact"),
]

FOOTER_SELL = [
    ("Sell Your Singles", "/pages/sell-singles"),
    ("Sell Your Bulk", "/pages/sell-bulk"),
    ("Sell Your Sealed", "/pages/sell-sealed"),
    ("Sell Pokémon Cards", "/pages/sell-pokemon-cards-pittsburgh"),
    ("Sell Magic Cards", "/pages/sell-magic-cards-pittsburgh"),
    ("Sell One Piece Cards", "/pages/sell-one-piece-cards-pittsburgh"),
    ("Sell Lorcana Cards", "/pages/sell-lorcana-cards-pittsburgh"),
    ("How It Works", "/pages/how-it-works"),
    ("Selling Guides", "/blogs/news"),
]

FOOTER_LINKS = [
    ("Contact", "/pages/contact"),
    ("Privacy Policy", "/policies/privacy-policy"),
    ("Refund Policy", "/policies/refund-policy"),
    ("Terms of Service", "/policies/terms-of-service"),
    ("Shipping Policy", "/policies/shipping-policy"),
    ("About Us", "/pages/about-us"),
    ("Shop Our Stores", "/pages/buy-from-us"),
]

ORG_JSONLD = {
    "@context": "https://schema.org",
    "@type": "Organization",
    "name": "M2M Collectibles LLC",
    "alternateName": "M2M Collectibles",
    "url": DOMAIN + "/",
    "logo": DOMAIN + "/assets/logo.png",
    "email": "support@m2mcollectibles.com",
    "telephone": "+1-412-357-6076",
    "address": {"@type": "PostalAddress", "addressLocality": "Pittsburgh",
                "addressRegion": "PA", "addressCountry": "US"},
    "areaServed": {"@type": "Country", "name": "United States"},
    "description": ("M2M Collectibles LLC is a Pittsburgh, Pennsylvania card business that buys Magic: The Gathering, "
                    "Pokémon, One Piece and Disney Lorcana cards (singles, bulk and sealed product) by mail from "
                    "sellers anywhere in the US, through its TCG Bulk buyer page, and pays by PayPal."),
    "knowsAbout": ["Magic: The Gathering", "Pokémon Trading Card Game", "One Piece Card Game", "Disney Lorcana",
                   "Selling trading cards", "Bulk trading cards"],
    "contactPoint": {"@type": "ContactPoint", "contactType": "customer support",
                     "email": "support@m2mcollectibles.com", "telephone": "+1-412-357-6076",
                     "areaServed": "US", "availableLanguage": "English"},
    "sameAs": ["https://x.com/M2M_Shop_412",
               "https://www.tcgplayer.com/sellers/M2M-COLLECTIBLES/ea5ffd9f/feedback",
               "https://www.ebay.com/str/m2mcollectibles",
               "https://manapool.com/shop/m2mcollectibles"],
}

WEBSITE_JSONLD = {"@context": "https://schema.org", "@type": "WebSite", "name": "M2M Collectibles",
                  "url": DOMAIN + "/", "publisher": {"@type": "Organization", "name": "M2M Collectibles LLC"}}

TITLES = {}  # url -> short page name, filled in main() for related links and breadcrumbs



def asset_ver(name):
    """Short content hash so browsers and Cloudflare fetch a changed file right away."""
    return hashlib.sha1((OUT / "assets" / name).read_bytes()).hexdigest()[:8]

def esc(s):
    return html.escape(s, quote=True)


def parse(path):
    text = path.read_text(encoding="utf-8")
    head, _, body = text.partition("\n---\n")
    meta = {}
    for line in head.splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip()
    return meta, body


def url_for(rel):
    """src/index.html -> /, src/pages/x.html -> /pages/x"""
    p = rel.with_suffix("").as_posix()
    if p == "index":
        return "/"
    return "/" + p


def nav_html(current):
    items = []
    for label, target in NAV:
        if isinstance(target, list):
            sub = "".join(
                f'<li><a href="{h}"{" aria-current=\"page\"" if h == current else ""}>{esc(l)}</a></li>'
                for l, h in target)
            items.append(f'<li><details><summary>{esc(label)}</summary><ul>{sub}</ul></details></li>')
        else:
            cur = ' aria-current="page"' if target == current else ""
            items.append(f'<li><a href="{target}"{cur}>{esc(label)}</a></li>')
    items.append(f'<li class="nav-cta"><a class="btn btn-small" href="{TCGBULK}">Sell your cards</a></li>')
    return "<ul>" + "".join(items) + "</ul>"


def strip_tags(t):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", t))).strip()


def faq_jsonld(body):
    """Builds FAQPage data from every <div class="faq"> block (h3 question, following p answer)."""
    qa = []
    for block in re.findall(r'<div class="faq">(.*?)</div>', body, re.S):
        for q, a in re.findall(r"<h3>(.*?)</h3>\s*<p>(.*?)</p>", block, re.S):
            qa.append({"@type": "Question", "name": strip_tags(q),
                       "acceptedAnswer": {"@type": "Answer", "text": strip_tags(a)}})
    if not qa:
        return ""
    data = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": qa}
    return f'<script type="application/ld+json">{json.dumps(data, ensure_ascii=False)}</script>'


def crumbs_jsonld(url, name):
    if url == "/":
        return ""
    items = [("Home", "/")]
    if url.startswith("/blogs/news/"):
        items.append(("Selling Guides", "/blogs/news"))
    items.append((name, url))
    data = {"@context": "https://schema.org", "@type": "BreadcrumbList",
            "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": n, "item": DOMAIN + u}
                                for i, (n, u) in enumerate(items)]}
    return f'<script type="application/ld+json">{json.dumps(data, ensure_ascii=False)}</script>'


def related_html(meta):
    urls = [u.strip() for u in meta.get("related", "").split(",") if u.strip()]
    if not urls:
        return ""
    links = "".join(f'<a class="chip" href="{u}">{esc(TITLES.get(u, u))}</a>' for u in urls)
    return f'<div class="wrap related"><h2>Keep reading</h2><div class="chip-row left">{links}</div></div>'


def cta_html(meta):
    kind = meta.get("cta", "sell")
    if kind == "none":
        return ""
    if kind == "buyer":
        return ('<section class="cta-band"><div class="wrap"><h2>Selling cards instead?</h2>'
                '<p>We buy Magic, Pokémon, One Piece and Disney Lorcana singles, bulk and sealed, by mail from anywhere in the US.</p>'
                f'<div class="btn-row center"><a class="btn" href="{TCGBULK}">See our buy rates</a></div></div></section>')
    return ('<section class="cta-band"><div class="wrap"><h2>Ready to sell your cards?</h2>'
            '<p>See today\'s rates, enter your cards and get your offer before you ship anything. Mail-in from anywhere in the US.</p>'
            f'<div class="btn-row center"><a class="btn" href="{TCGBULK}">See our buy rates</a>'
            '<a class="btn btn-outline" href="/pages/how-it-works">How it works</a></div></div></section>')


def ga_snippet():
    if not GA_ID:
        return ""
    return (f'<script async src="https://www.googletagmanager.com/gtag/js?id={GA_ID}"></script>'
            f"<script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments);}}"
            f"gtag('js',new Date());gtag('config','{GA_ID}');</script>")


def layout(meta, body, url):
    title = meta["title"]
    desc = meta.get("description", "")
    canonical = DOMAIN + url
    robots = '<meta name="robots" content="noindex">' if meta.get("noindex") == "yes" else ""
    extra_head = meta.get("head", "")
    og_type = "article" if meta.get("type") == "article" else "website"
    jsonld = ""
    if url == "/":
        jsonld = (f'<script type="application/ld+json">{json.dumps(ORG_JSONLD, ensure_ascii=False)}</script>'
                  f'<script type="application/ld+json">{json.dumps(WEBSITE_JSONLD, ensure_ascii=False)}</script>')
    if meta.get("type") == "article":
        art = {
            "@context": "https://schema.org", "@type": "BlogPosting",
            "headline": meta.get("h1", title), "datePublished": meta.get("date", ""),
            "author": {"@type": "Organization", "name": "M2M Collectibles"},
            "publisher": {"@type": "Organization", "name": "M2M Collectibles",
                          "logo": {"@type": "ImageObject", "url": DOMAIN + "/assets/logo.png"}},
            "mainEntityOfPage": canonical,
        }
        jsonld = f'<script type="application/ld+json">{json.dumps(art, ensure_ascii=False)}</script>'
    if meta.get("noindex") != "yes":
        jsonld += faq_jsonld(body) + crumbs_jsonld(url, TITLES.get(url, title))
    year = datetime.date.today().year
    footer_links = " · ".join(f'<a href="{h}">{esc(l)}</a>' for l, h in FOOTER_LINKS)
    footer_sell = " · ".join(f'<a href="{h}">{esc(l)}</a>' for l, h in FOOTER_SELL)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{canonical}">
{robots}
<meta property="og:site_name" content="M2M Collectibles">
<meta property="og:type" content="{og_type}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{canonical}">
<meta property="og:image" content="{DOMAIN}/assets/share.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="M2M Collectibles: we buy Magic, Pokémon, One Piece and Lorcana cards">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:site" content="@M2M_Shop_412">
<meta name="theme-color" content="#111112">
<link rel="icon" type="image/png" sizes="48x48" href="/assets/favicon-48.png">
<link rel="apple-touch-icon" href="/assets/apple-touch-icon.png">
<link rel="stylesheet" href="/assets/site.css?v={asset_ver("site.css")}">
<script>document.documentElement.classList.add('js')</script>
<script src="/assets/site.js?v={asset_ver("site.js")}" defer></script>
{ga_snippet()}
{jsonld}
{extra_head}
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<div class="announce">We buy Magic, Pokémon, One Piece &amp; Lorcana</div>
<header class="site-header">
  <div class="wrap header-row">
    <a class="brand" href="/"><img src="/assets/logo.png" alt="M2M Collectibles logo" width="48" height="48"><span>M2M Collectibles</span></a>
    <button class="menu-btn" type="button" aria-expanded="false" aria-controls="site-nav">Menu</button>
    <nav class="nav" id="site-nav" aria-label="Main">{nav_html(url)}</nav>
  </div>
</header>
<main id="main">
{body.strip()}
{related_html(meta)}
{cta_html(meta)}
</main>
<footer class="site-footer">
  <div class="wrap">
    <div class="footer-grid">
      <div>
        <h2>M2M Collectibles</h2>
        <p>We buy Magic, Pokémon, One Piece and Lorcana. Based in Pittsburgh.</p>
        <p><a href="mailto:support@m2mcollectibles.com">support@m2mcollectibles.com</a> · <a href="tel:+14123576076">(412) 357-6076</a></p>
      </div>
      <div>
        <div class="signup-title" id="signup-title">Get notified when our buy rates go up</div>
        <form class="signup" action="{SIGNUP_ACTION}" method="POST" aria-labelledby="signup-title" data-ajax data-ok="Thanks! We'll email you when our buy rates go up.">
          <input type="hidden" name="access_key" value="{FORM_KEY}">
          <input type="hidden" name="subject" value="New buy-rate signup from m2mcollectibles.com">
          <input type="hidden" name="from_name" value="M2M website signup">
          <input type="checkbox" name="botcheck" class="hp" tabindex="-1" autocomplete="off" aria-hidden="true">
          <label class="hp" for="signup-email">Email address</label>
          <input id="signup-email" type="email" name="email" placeholder="Email address" required autocomplete="email">
          <button class="btn" type="submit">Sign up</button>
        </form>
        <p class="form-status" role="status" aria-live="polite"></p>
      </div>
    </div>
    <nav class="footer-links" aria-label="Selling">{footer_sell}</nav>
    <nav class="footer-links small" aria-label="Footer">{footer_links}</nav>
    <div class="copy">
      <span>© {year} M2M Collectibles LLC</span>
      <a href="https://x.com/M2M_Shop_412" rel="me noopener">M2M on X</a>
    </div>
  </div>
</footer>
</body>
</html>
"""


def fill(body):
    return (body.replace("{{TCGBULK}}", TCGBULK)
                .replace("{{TCGBULK_SINGLES}}", TCGBULK_SINGLES)
                .replace("{{FORM_ACTION}}", FORM_ACTION)
                .replace("{{FORM_KEY}}", FORM_KEY)
                .replace("{{FORM_SERVICE}}", FORM_SERVICE_NAME)
                .replace("{{ANALYTICS}}",
                         "We use Google Analytics to count visits and see which pages are read. It sets cookies and "
                         "collects details such as your browser, device and the pages you view. Google's policy is at "
                         '<a href="https://policies.google.com/privacy">policies.google.com/privacy</a>.'
                         if GA_ID else
                         "We do not use analytics or advertising cookies on this site."))


def main():
    pages = []
    for path in sorted(SRC.rglob("*.html")):
        meta, _ = parse(path)
        TITLES[url_for(path.relative_to(SRC))] = meta.get("name") or meta["title"].split(" | ")[0]
    for path in sorted(SRC.rglob("*.html")):
        rel = path.relative_to(SRC)
        meta, body = parse(path)
        url = url_for(rel)
        out = OUT / ("index.html" if url == "/" else rel)
        if rel.name == "404.html":
            out = OUT / "404.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(layout(meta, fill(body), url), encoding="utf-8")
        if meta.get("noindex") != "yes" and rel.name != "404.html":
            pages.append((url, meta.get("lastmod", datetime.date.today().isoformat())))
    sm = ['<?xml version="1.0" encoding="UTF-8"?>',
          '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for url, lastmod in pages:
        sm.append(f"  <url><loc>{DOMAIN}{url}</loc><lastmod>{lastmod}</lastmod></url>")
    sm.append("</urlset>")
    (OUT / "sitemap.xml").write_text("\n".join(sm) + "\n", encoding="utf-8")
    (OUT / "robots.txt").write_text(
        "# Search engines and AI assistants are welcome to read this whole site.\n"
        f"User-agent: *\nAllow: /\n\nSitemap: {DOMAIN}/sitemap.xml\n", encoding="utf-8")
    llms = ROOT / "tools" / "llms.txt"
    if llms.exists():
        (OUT / "llms.txt").write_text(llms.read_text(encoding="utf-8"), encoding="utf-8")
    # IndexNow key file, so Bing and other engines accept our "page changed" pings.
    ink = ROOT / "tools" / "indexnow-key.txt"
    if ink.exists():
        key = ink.read_text(encoding="utf-8").strip()
        (OUT / f"{key}.txt").write_text(key, encoding="utf-8")
    cname = OUT / "CNAME"
    if DOMAIN_LIVE:
        cname.write_text("m2mcollectibles.com\n", encoding="utf-8")
    elif cname.exists():
        cname.unlink()
    (OUT / ".nojekyll").write_text("", encoding="utf-8")
    todos = 0
    for f in OUT.rglob("*.html"):
        n = f.read_text(encoding="utf-8").count("TODO-MARK")
        if n:
            todos += n
            print(f"  {n} placeholder(s) in {f.relative_to(OUT)}")
    print(f"Built {len(pages)} indexed pages. Placeholders left: {todos}")


if __name__ == "__main__":
    sys.exit(main())
