#!/usr/bin/env python3
"""Builds guides/*.html, guides/index.html and sitemap.xml from _src/pages/*.html.

Each page source starts with a <!--meta {json} --> block (slug, title, h1, description,
lede, updated, order), followed by the article body HTML. GitHub Pages ignores _src/.

Run from anywhere:  python3 _src/build.py
"""
import html, json, pathlib, re

ROOT = pathlib.Path(__file__).resolve().parent.parent
BASE = "https://istlyfe.github.io/footballerlife-site/"
APP_URL = "https://apps.apple.com/app/id6810727796"
# Reuse the exact Apple logo from the home page.
APPLE_SVG = re.search(r'<svg viewBox="0 0 24 24".*?</svg>', (ROOT / "index.html").read_text(), re.S).group(0)

HEAD = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{description}">
<link rel="canonical" href="{url}">
<meta name="apple-itunes-app" content="app-id=6810727796">
<meta property="og:type" content="{og_type}">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{description}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{base}img/match_centre.jpg">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="../img/icon.png">
<link rel="apple-touch-icon" href="../img/icon.png">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Barlow+Condensed:wght@700;800;900&family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="../css/guide.css">
<script type="application/ld+json">{jsonld}</script>
</head>
<body>
<header>
  <div class="wrap">
    <a class="brand" href="../"><img src="../img/icon.png" alt=""><span>Footballer Life</span></a>
    <a class="get" href="{app}">Get the game</a>
  </div>
</header>
"""

FOOT = """<footer>
  <div class="wrap">
    <div><a href="../">Home</a><a href="./">Guides</a><a href="../privacy.html">Privacy Policy</a><a href="../support.html">Support</a></div>
    <div>© 2026 Footballer Life</div>
  </div>
</footer>
</body>
</html>
"""

CTA = """<div class="cta">
  <div><b>Try Footballer Life</b><p>Play, manage or own the club. Free on iPhone, no ads, no tracking. Pro is a one-time unlock.</p></div>
  <a class="store" href="{app}">{svg}<span><small>Download on the</small><b>App Store</b></span></a>
</div>
"""


def load_pages():
    pages = []
    for path in sorted((ROOT / "_src" / "pages").glob("*.html")):
        text = path.read_text()
        m = re.match(r"\s*<!--meta\s*(\{.*?\})\s*-->\s*", text, re.S)
        if not m:
            raise SystemExit(f"{path.name}: missing <!--meta {{...}} --> block")
        meta = json.loads(m.group(1))
        meta["body"] = text[m.end():]
        pages.append(meta)
    return sorted(pages, key=lambda p: p["order"])


def esc(s):
    return html.escape(s, quote=True)


def render_page(p, pages):
    url = f"{BASE}guides/{p['slug']}.html"
    jsonld = json.dumps([
        {"@context": "https://schema.org", "@type": "Article", "headline": p["h1"], "description": p["description"],
         "dateModified": p["updated"], "mainEntityOfPage": url, "image": f"{BASE}img/match_centre.jpg",
         "author": {"@type": "Organization", "name": "Footballer Life"},
         "publisher": {"@type": "Organization", "name": "Footballer Life"}},
        {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Footballer Life", "item": BASE},
            {"@type": "ListItem", "position": 2, "name": "Guides", "item": f"{BASE}guides/"},
            {"@type": "ListItem", "position": 3, "name": p["h1"], "item": url}]},
    ], separators=(",", ":"))
    others = "\n".join(f'    <li><a href="{o["slug"]}.html">{esc(o["h1"])}</a></li>' for o in pages if o is not p)
    out = HEAD.format(title=esc(p["title"]), description=esc(p["description"]), url=url, og_type="article",
                      base=BASE, jsonld=jsonld, app=APP_URL)
    out += f"""<main class="article">
  <div class="crumbs"><a href="../">Home</a> › <a href="./">Guides</a></div>
  <span class="eyebrow">Guide</span>
  <h1 class="display">{esc(p["h1"])}</h1>
  <p class="lede">{p["lede"]}</p>
  <p class="meta">Updated {p["updated_label"]} · By the Footballer Life developer</p>
{p["body"].rstrip()}
{CTA.format(app=APP_URL, svg=APPLE_SVG)}
  <nav class="more" aria-label="More guides">
    <span class="eyebrow">More guides</span>
    <ul>
{others}
    </ul>
  </nav>
</main>
"""
    return out + FOOT


def render_index(pages):
    url = f"{BASE}guides/"
    jsonld = json.dumps({"@context": "https://schema.org", "@type": "CollectionPage", "name": "Football game guides",
                         "url": url}, separators=(",", ":"))
    items = "\n".join(
        f'  <div class="pick"><h3><a href="{p["slug"]}.html">{esc(p["h1"])}</a></h3><p>{esc(p["description"])}</p></div>'
        for p in pages)
    out = HEAD.format(title="Football game guides for iPhone | Footballer Life",
                      description="Honest guides to football career, manager and life sim games on iPhone, from the developer of Footballer Life.",
                      url=url, og_type="website", base=BASE, jsonld=jsonld, app=APP_URL)
    out += f"""<main class="article">
  <div class="crumbs"><a href="../">Home</a></div>
  <span class="eyebrow">Guides</span>
  <h1 class="display">Football game guides</h1>
  <p class="lede">Honest guides to football career, manager and life sim games on iPhone. We make Footballer Life, so we say so wherever it appears.</p>
{items}
{CTA.format(app=APP_URL, svg=APPLE_SVG)}
</main>
"""
    return out + FOOT


def render_sitemap(pages):
    urls = [(BASE, None), (f"{BASE}guides/", max((p["updated"] for p in pages), default=None))] + [(f"{BASE}guides/{p['slug']}.html", p["updated"]) for p in pages]
    urls += [(f"{BASE}support.html", None), (f"{BASE}privacy.html", None)]
    rows = "\n".join(f"  <url><loc>{u}</loc>{f'<lastmod>{d}</lastmod>' if d else ''}</url>" for u, d in urls)
    return f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{rows}\n</urlset>\n'


if __name__ == "__main__":
    pages = load_pages()
    out_dir = ROOT / "guides"
    out_dir.mkdir(exist_ok=True)
    for p in pages:
        (out_dir / f"{p['slug']}.html").write_text(render_page(p, pages))
    (out_dir / "index.html").write_text(render_index(pages))
    (ROOT / "sitemap.xml").write_text(render_sitemap(pages))
    print(f"Built {len(pages)} guides, guides/index.html and sitemap.xml")
