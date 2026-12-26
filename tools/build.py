#!/usr/bin/env python3
"""Builds the M2M Collectibles static site.

Source: src/**/*.html  (front matter lines "key: value", then a line "---", then the page body HTML)
Output: docs/  (plain HTML, served by GitHub Pages from the main branch /docs folder)

Run:  python3 -I tools/build.py
"""
import datetime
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
DOMAIN_LIVE = False
TCGBULK = "https://app.tcgbulk.com/buyer/m2m-collectibles?utm_source=website"
TCGBULK_SINGLES = "https://app.tcgbulk.com/buyer/m2m-collectibles?tab=singles&utm_source=website"
# --------------------------------------------------------------------------

NAV = [
    ("Home", "/"),
    ("Sell Your Singles", "/pages/sell-singles"),
    ("Sell Your Bulk", "/pages/sell-bulk"),
    ("Sell Your Sealed", "/pages/sell-sealed"),
    ("Buy Cards From Us", "/pages/buy-from-us"),
    ("How It Works", "/pages/how-it-works"),
    ("About Us", "/pages/about-us"),
    ("Contact", "/pages/contact"),
    ("Sell by Game", [
        ("Pokémon", "/pages/sell-pokemon-cards-pittsburgh"),
        ("Magic: The Gathering", "/pages/sell-magic-cards-pittsburgh"),
        ("One Piece", "/pages/sell-one-piece-cards-pittsburgh"),
        ("Disney Lorcana", "/pages/sell-lorcana-cards-pittsburgh"),
    ]),
    ("Blog", "/blogs/news"),
]

FOOTER_LINKS = [
    ("Contact", "/pages/contact"),
    ("Privacy Policy", "/policies/privacy-policy"),
    ("Refund Policy", "/policies/refund-policy"),
    ("Terms of Service", "/policies/terms-of-service"),
    ("Shipping Policy", "/policies/shipping-policy"),
    ("About Us", "/pages/about-us"),
    ("Blog", "/blogs/news"),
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
    "areaServed": "US",
    "sameAs": ["https://x.com/M2M_Shop_412"],
}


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
            cls = ' class="buy-link"' if target == "/pages/buy-from-us" else ""
            cur = ' aria-current="page"' if target == current else ""
            items.append(f'<li><a href="{target}"{cls}{cur}>{esc(label)}</a></li>')
    return "<ul>" + "".join(items) + "</ul>"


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
        jsonld = f'<script type="application/ld+json">{json.dumps(ORG_JSONLD, ensure_ascii=False)}</script>'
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
    year = datetime.date.today().year
    footer_links = " · ".join(f'<a href="{h}">{esc(l)}</a>' for l, h in FOOTER_LINKS)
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
<meta property="og:image" content="{DOMAIN}/assets/logo.png">
<meta name="twitter:card" content="summary">
<meta name="twitter:site" content="@M2M_Shop_412">
<meta name="theme-color" content="#111112">
<link rel="icon" type="image/png" sizes="48x48" href="/assets/favicon-48.png">
<link rel="apple-touch-icon" href="/assets/apple-touch-icon.png">
<link rel="stylesheet" href="/assets/site.css">
<script>document.documentElement.classList.add('js')</script>
<script src="/assets/site.js" defer></script>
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
    <nav class="footer-links" aria-label="Footer">{footer_links}</nav>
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
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {DOMAIN}/sitemap.xml\n", encoding="utf-8")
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
