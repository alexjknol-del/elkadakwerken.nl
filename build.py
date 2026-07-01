#!/usr/bin/env python3
"""Statische-site generator voor elkadakwerken.nl
Leest markdown met YAML front matter uit content/, rendert Jinja2-templates
naar dist/ met schone URL's (map/index.html). Klaar voor Cloudflare Pages.
"""
import os, re, json, shutil, datetime
import yaml
import markdown
from jinja2 import Environment, FileSystemLoader, select_autoescape

ROOT = os.path.dirname(os.path.abspath(__file__))
CONTENT = os.path.join(ROOT, "content")
TEMPLATES = os.path.join(ROOT, "templates")
STATIC = os.path.join(ROOT, "static")
DIST = os.path.join(ROOT, "dist")

SITE = {
    "name": "elkadakwerken.nl",
    "url": "https://elkadakwerken.nl",
    "year": datetime.date.today().year,
    "nav": [
        {"key": "home", "label": "Home", "url": "/"},
        {"key": "over", "label": "Over", "url": "/over/"},
        {"key": "kennisbank", "label": "Kennisbank", "url": "/kennisbank/"},
        {"key": "nieuws", "label": "Nieuws", "url": "/nieuws/"},
        {"key": "contact", "label": "Contact", "url": "/contact/"},
    ],
}

MONTHS = ["", "januari", "februari", "maart", "april", "mei", "juni",
          "juli", "augustus", "september", "oktober", "november", "december"]

def nl_date(d):
    if isinstance(d, str):
        d = datetime.date.fromisoformat(d)
    return f"{d.day} {MONTHS[d.month]} {d.year}"

def iso(d):
    if isinstance(d, datetime.date):
        return d.isoformat()
    return str(d)

md = markdown.Markdown(extensions=["extra", "sane_lists"])

def render_md(text):
    md.reset()
    return md.convert(text)

def parse(path):
    raw = open(path, encoding="utf-8").read()
    m = re.match(r"^---\n(.*?)\n---\n?(.*)$", raw, re.S)
    if not m:
        return {}, raw
    meta = yaml.safe_load(m.group(1)) or {}
    return meta, m.group(2)

PLAY = ('<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">'
        '<path d="M8 5.5v13l11-6.5z"/></svg>')

def video_html(vid, caption):
    lbl = (caption or "Video").replace('"', "'")
    return (
        f'<div class="video-solo">'
        f'<button class="vframe" data-id="{vid}" aria-label="Video afspelen: {lbl}">'
        f'<span class="play">{PLAY}</span>'
        f'<span class="vlabel">{lbl}</span></button>'
        f'<p class="muted" style="font-size:.88rem;margin-top:.55rem">{caption}</p>'
        f'</div>'
    )

def inject_video(html, meta):
    if meta.get("video"):
        block = video_html(meta["video"], meta.get("video_caption", ""))
        if "{{VIDEO}}" in html:
            html = html.replace("<p>{{VIDEO}}</p>", block).replace("{{VIDEO}}", block)
        else:
            html += block
    else:
        html = html.replace("<p>{{VIDEO}}</p>", "").replace("{{VIDEO}}", "")
    return html

# ---- Jinja ----
env = Environment(loader=FileSystemLoader(TEMPLATES),
                  autoescape=select_autoescape(["html"]))

# ---- content inladen ----
def load_dir(sub):
    items = []
    d = os.path.join(CONTENT, sub)
    for f in sorted(os.listdir(d)):
        if not f.endswith(".md"):
            continue
        meta, body = parse(os.path.join(d, f))
        meta["_slug"] = f[:-3]
        meta["_body_md"] = body
        items.append(meta)
    return items

kb = load_dir("kennisbank")
kb.sort(key=lambda x: x.get("order", 99))
for k in kb:
    k["url"] = f"/kennisbank/{k['_slug']}/"

news = load_dir("nieuws")
for n in news:
    n["url"] = f"/nieuws/{n['_slug']}/"
    n["date_nl"] = nl_date(n["date"])
    n["date"] = iso(n["date"])
news.sort(key=lambda x: x["date"], reverse=True)

pages = load_dir("pages")

kb_by_slug = {k["_slug"]: k for k in kb}
kb_footer = kb[:6]

# ---- output helpers ----
def ensure(p):
    os.makedirs(p, exist_ok=True)

def write(url, html):
    if url == "/":
        path = os.path.join(DIST, "index.html")
    else:
        path = os.path.join(DIST, url.strip("/"), "index.html")
    ensure(os.path.dirname(path))
    open(path, "w", encoding="utf-8").write(html)

def base_ctx(page):
    return {"site": SITE, "page": page, "kb_footer": kb_footer}

def website_schema():
    return json.dumps({
        "@context": "https://schema.org",
        "@type": "WebSite",
        "name": SITE["name"],
        "url": SITE["url"],
        "inLanguage": "nl-NL",
        "publisher": {"@type": "Organization", "name": SITE["name"], "url": SITE["url"]},
    }, ensure_ascii=False)

def article_schema(page, section):
    return json.dumps({
        "@context": "https://schema.org",
        "@type": "Article",
        "headline": page["title"],
        "description": page.get("description") or page.get("summary", ""),
        "inLanguage": "nl-NL",
        "articleSection": section,
        "mainEntityOfPage": SITE["url"] + page["url"],
        "author": {"@type": "Organization", "name": SITE["name"]},
        "publisher": {"@type": "Organization", "name": SITE["name"], "url": SITE["url"]},
        **({"datePublished": page["date"], "dateModified": page["date"]} if page.get("date") else {}),
    }, ensure_ascii=False)

urls = []

# ---- home ----
home = {"home": True, "title": "elkadakwerken.nl - informatieplatform over dakwerken en dakbedekking",
        "description": "Onafhankelijk informatieplatform over daken: uitleg over bitumen, dakpannen, isolatie, lekkage en onderhoud, plus nieuws.",
        "url": "/", "nav_key": "home", "schema": website_schema()}
ctx = base_ctx(home)
ctx.update(kb_home=kb[:8], news_home=news[:3])
write("/", env.get_template("home.html").render(**ctx))
urls.append(("/", "1.0"))

# ---- kennisbank index ----
kbi = {"title": "Kennisbank dakwerken en dakbedekking", "nav_key": "kennisbank",
       "description": "Kennisbank met uitleg over dakbedekking, isolatie, lekkage, onderhoud, schoorsteen, dakgoot en meer.",
       "url": "/kennisbank/"}
ctx = base_ctx(kbi); ctx.update(kb_all=kb)
write("/kennisbank/", env.get_template("kennisbank_index.html").render(**ctx))
urls.append(("/kennisbank/", "0.9"))

# ---- kennisbank artikelen ----
for k in kb:
    body = inject_video(render_md(k["_body_md"]), k)
    k["body"] = body
    k["nav_key"] = "kennisbank"
    k["description"] = k.get("description") or k.get("summary", "")
    k["related_items"] = [kb_by_slug[s] for s in k.get("related", []) if s in kb_by_slug]
    k["schema"] = article_schema(k, "Kennisbank")
    write(k["url"], env.get_template("kennisbank_article.html").render(**base_ctx(k)))
    urls.append((k["url"], "0.7"))

# ---- nieuws index ----
ni = {"title": "Nieuws over daken en dakbedekking", "nav_key": "nieuws",
      "description": "Nieuws en achtergrond over daken: renovatie, isolatie, wit bitumen, zonnepanelen en seizoensonderhoud.",
      "url": "/nieuws/"}
ctx = base_ctx(ni); ctx.update(news_all=news)
write("/nieuws/", env.get_template("nieuws_index.html").render(**ctx))
urls.append(("/nieuws/", "0.9"))

# ---- nieuws artikelen ----
for n in news:
    body = inject_video(render_md(n["_body_md"]), n)
    n["body"] = body
    n["nav_key"] = "nieuws"
    n["description"] = n.get("description") or n.get("summary", "")
    n["related_kb_items"] = [kb_by_slug[s] for s in n.get("related_kb", []) if s in kb_by_slug]
    n["og_type"] = "article"
    n["schema"] = article_schema(n, "Nieuws")
    write(n["url"], env.get_template("nieuws_article.html").render(**base_ctx(n)))
    urls.append((n["url"], "0.7"))

# ---- vaste pagina's ----
for p in pages:
    p["body"] = render_md(p["_body_md"])
    p["url"] = f"/{p['slug']}/"
    p["nav_key"] = p.get("nav_key", "")
    write(p["url"], env.get_template("page.html").render(**base_ctx(p)))
    urls.append((p["url"], "0.4" if p.get("noindexfoot") else "0.6"))

# ---- static kopiëren ----
for name in os.listdir(STATIC):
    src = os.path.join(STATIC, name)
    dst = os.path.join(DIST, name)
    if os.path.isdir(src):
        shutil.copytree(src, dst, dirs_exist_ok=True)
    else:
        shutil.copy2(src, dst)

# ---- sitemap ----
today = datetime.date.today().isoformat()
sm = ['<?xml version="1.0" encoding="UTF-8"?>',
      '<urlset xmlns="http://www.sitemap.org/schemas/sitemap/0.9">'.replace("sitemap.org", "sitemaps.org")]
for u, prio in urls:
    sm.append(f"  <url><loc>{SITE['url']}{u}</loc><lastmod>{today}</lastmod><priority>{prio}</priority></url>")
sm.append("</urlset>")
open(os.path.join(DIST, "sitemap.xml"), "w", encoding="utf-8").write("\n".join(sm))

# ---- robots ----
open(os.path.join(DIST, "robots.txt"), "w", encoding="utf-8").write(
    f"User-agent: *\nAllow: /\n\nSitemap: {SITE['url']}/sitemap.xml\n")

# ---- 404 ----
nf = {"title": "Pagina niet gevonden", "nav_key": "", "url": "/404.html",
      "description": "De opgevraagde pagina bestaat niet.",
      "lead": "Deze pagina bestaat niet of is verplaatst.",
      "body": '<p>Terug naar de <a href="/">homepage</a> of bekijk de <a href="/kennisbank/">kennisbank</a>.</p>'}
open(os.path.join(DIST, "404.html"), "w", encoding="utf-8").write(
    env.get_template("page.html").render(**base_ctx(nf)))

print(f"Gebouwd: {len(urls)} pagina's naar dist/")
