"""Render every content/pages/**/*.json into a fast static site in site/.
One page = one JSON file. Adds sitemap.xml, robots.txt, hreflang alternates and
an index. No dependencies beyond the Python standard library."""
import json, shutil, html
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "site"
E = lambda s: html.escape(str(s), quote=True)
RTL = {"ar", "he", "fa", "ur"}
LOCALE = {"en": "en_GB", "de": "de_DE", "tr": "tr_TR", "ar": "ar_AR", "fr": "fr_FR", "es": "es_ES",
          "it": "it_IT", "nl": "nl_NL", "sv": "sv_SE", "ms": "ms_MY", "id": "id_ID", "pt": "pt_PT"}
LANG_NAMES = {"en": "English", "de": "Deutsch", "tr": "Türkçe", "ar": "العربية", "fr": "Français",
              "es": "Español", "it": "Italiano", "nl": "Nederlands", "sv": "Svenska", "ms": "Bahasa Melayu",
              "id": "Bahasa Indonesia", "pt": "Português", "da": "Dansk", "no": "Norsk", "pl": "Polski"}
# Offers the visitor's own language when this page exists in it (uses the hreflang links in <head>).
LANG_JS = r"""<script>(function(){var l=(navigator.language||'').slice(0,2).toLowerCase(),h=document.documentElement.lang;
if(!l||l===h)return;var a=document.querySelector('link[rel=alternate][hreflang="'+l+'"]');if(!a)return;
var d=document.createElement('a');d.href=a.href;d.className='langhint';d.textContent=(window.LANG_NAMES||{})[l]||l;
d.insertAdjacentHTML('afterbegin','<span>\u{1F310}</span> ');document.body.insertBefore(d,document.body.firstChild)})();</script>"""

def load_pages():
    pages = []
    for f in sorted((ROOT / "content/pages").rglob("*.json")):
        p = json.loads(f.read_text())
        if p.get("status", "live") != "live":
            continue
        pages.append(p)
    return pages

def render(p, site, facts, alternates, url=None, extra=""):
    url = url or f"{site['base_url'].rstrip('/')}/{p['slug']}/"
    donate = facts["donate_url"]
    photo = facts["photos"][0]
    photo2 = facts["photos"][1] if len(facts["photos"]) > 1 else None
    stats = "".join(f'<div><b>{E(n)}</b><span>{E(t)}</span></div>' for n, t in p["stats"])
    story = "".join(f"<p>{E(x)}</p>" for x in p["story"])
    needs = "".join(f"<li>{E(x)}</li>" for x in p["needs"])
    news = ""
    if p.get("news"):
        n = p["news"]
        news = (f'<section class="news"><div class="w"><h2>{E(n["heading"])}</h2><p>{E(n["summary"])}</p>'
                f'<p class="src">{E(n["source_label"])}: <a href="{E(n["url"])}" rel="nofollow noopener">{E(n["source"])}</a>, {E(n["date"])}</p></div></section>')
    tears = ""
    t = facts.get("tent_tears")
    if t and p.get("tears_heading"):
        imgs = "".join(f'<img src="/img/{E(x)}" alt="{E(p["tears_caption"])}" loading="lazy">' for x in t["photos"][1:])
        tears = (f'<section><div class="w"><h2>{E(p["tears_heading"])}</h2><p>{E(p["tears_caption"])}</p><div class="tears">'
                 f'<video src="/video/{E(t["video"])}" poster="/img/{E(t["poster"])}" autoplay muted loop playsinline preload="metadata"></video>{imgs}</div></div></section>')
    alt = "".join(f'<link rel="alternate" hreflang="{E(l)}" href="{E(u)}">' for l, u in alternates)
    share = E(p["share_text"] + " " + url)
    from urllib.parse import quote
    q = quote(p["share_text"] + " " + url)
    gc = (f'<script data-goatcounter="https://{E(site["goatcounter"])}.goatcounter.com/count" async src="//gc.zgo.at/count.js"></script>'
          if site.get("goatcounter") else "")
    ld = json.dumps({"@context": "https://schema.org", "@type": "WebPage", "name": p["title"],
                     "description": p["description"], "inLanguage": p["lang"], "url": url,
                     "datePublished": p.get("date", date.today().isoformat())}, ensure_ascii=False)
    return f"""<!DOCTYPE html>
<html lang="{E(p['lang'])}" dir="{'rtl' if p['lang'] in RTL else 'ltr'}">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{E(p['title'])}</title>
<meta name="description" content="{E(p['description'])}">
<link rel="canonical" href="{E(url)}">{alt}
<meta property="og:type" content="article"><meta property="og:title" content="{E(p['title'])}">
<meta property="og:description" content="{E(p['description'])}"><meta property="og:url" content="{E(url)}">
<meta property="og:site_name" content="{E(site['site_name'])}"><meta property="og:locale" content="{E(LOCALE.get(p['lang'], p['lang']))}">
<meta property="og:image" content="{E(site['base_url'].rstrip('/'))}/img/{E(photo['file'])}">
<meta property="og:image:width" content="1000"><meta property="og:image:height" content="750"><meta property="og:image:alt" content="{E(photo['alt'])}">
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{E(p['title'])}">
<meta name="twitter:description" content="{E(p['description'])}"><meta name="twitter:image" content="{E(site['base_url'].rstrip('/'))}/img/{E(photo['file'])}">
<script type="application/ld+json">{ld}</script>
<link rel="stylesheet" href="/style.css">
</head>
<body>
<header><div class="w hero">
 <div>
  <h1>{E(p['h1'])}</h1>
  <p class="lead">{E(p['lead'])}</p>
  {f'<p class="urgent">{E(p["urgency"])}</p>' if p.get("urgency") else ''}
  <a class="btn" data-goatcounter-click="donate-top" href="{E(donate)}">{E(p['cta'])}</a>
  <p class="trust">{E(p['trust'])}</p>
 </div>
 <img src="/img/{E(photo['file'])}" alt="{E(photo['alt'])}" width="1000" height="750" fetchpriority="high">
</div></header>
{tears}
<section class="alt"><div class="w stats">{stats}</div></section>
{news}
<section><div class="w cols">
 <div><h2>{E(p['story_heading'])}</h2>{story}<blockquote>{E(p['quote'])}</blockquote>
  <p><a class="btn" data-goatcounter-click="donate-story" href="{E(donate)}">{E(p['cta'])}</a></p></div>
 {f'<img src="/img/{E(photo2["file"])}" alt="{E(photo2["alt"])}" loading="lazy" width="750" height="1000">' if photo2 else ''}
</div></section>
<section class="alt"><div class="w">
 <h2>{E(p['needs_heading'])}</h2><ul class="needs">{needs}</ul>
 <p><a class="btn" data-goatcounter-click="donate-bottom" href="{E(donate)}">{E(p['cta2'])}</a></p>
 <p>{E(p['share_label'])}</p>
 <div class="share">
  <a href="https://wa.me/?text={q}">WhatsApp</a>
  <a href="https://www.facebook.com/sharer/sharer.php?u={quote(url)}">Facebook</a>
  <a href="https://twitter.com/intent/tweet?text={q}">X</a>
  <a href="https://t.me/share/url?url={quote(url)}&text={quote(p['share_text'])}">Telegram</a>
 </div>
</div></section>
{extra}
<footer><div class="w">{E(p['footer'])}</div></footer>
<div class="sticky" id="sticky"><span>{E(p.get('sticky_text') or p['h1'])}</span><a class="btn" data-goatcounter-click="donate-sticky" href="{E(donate)}">{E(p.get('sticky_cta') or p['cta'])}</a></div>
<script>(function(){{var s=document.getElementById('sticky'),b=document.querySelector('header .btn');if(!('IntersectionObserver'in window)||!b){{s.classList.add('on');return}}new IntersectionObserver(function(e){{s.classList.toggle('on',!e[0].isIntersecting)}}).observe(b)}})();</script>
<script>window.LANG_NAMES={json.dumps(LANG_NAMES, ensure_ascii=False)}</script>{LANG_JS}
{gc}
</body></html>"""

def main():
    site = json.loads((ROOT / "config/site.json").read_text())
    facts = json.loads((ROOT / "story/facts.json").read_text())
    pages = load_pages()
    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / "img").mkdir(parents=True)
    for f in (ROOT / "story/photos").iterdir():
        shutil.copy(f, OUT / "img" / f.name)
    shutil.copytree(ROOT / "story/video", OUT / "video")
    shutil.copy(ROOT / "templates/style.css", OUT / "style.css")
    base = site["base_url"].rstrip("/")
    groups = {}
    for p in pages:
        groups.setdefault(p.get("group", p["slug"]), []).append(p)
    for p in pages:
        alts = [(q["lang"], f"{base}/{q['slug']}/") for q in groups[p.get("group", p["slug"])] if len(groups[p.get("group", p["slug"])]) > 1]
        d = OUT / p["slug"]
        d.mkdir(parents=True, exist_ok=True)
        (d / "index.html").write_text(render(p, site, facts, alts))
    home = json.loads((ROOT / "content/home.json").read_text())
    by_lang = {}
    for p in pages:
        by_lang.setdefault(p["lang"], []).append(p)
    blocks = "".join(
        f'<div class="lg" lang="{E(l)}" dir="{"rtl" if l in RTL else "ltr"}"><h3>{E(LANG_NAMES.get(l, l))}</h3><ul>'
        + "".join(f'<li><a href="/{E(p["slug"])}/">{E(p["h1"])}</a></li>' for p in ps) + "</ul></div>"
        for l, ps in sorted(by_lang.items(), key=lambda kv: (kv[0] != "en", kv[0])))
    extra = f'<section><div class="w"><h2>{E(home["languages_heading"])}</h2><div class="langs">{blocks}</div></div></section>'
    direct = groups.get(home.get("alternates_group", ""), [])
    alts = [("x-default", f"{base}/")] + [(q["lang"], f"{base}/{q['slug']}/") for q in direct if q["lang"] != home["lang"]]
    (OUT / "index.html").write_text(render(home, site, facts, alts, url=f"{base}/", extra=extra))
    today = date.today().isoformat()
    sm = "".join(f"<url><loc>{E(base)}/{E(p['slug'])}/</loc><lastmod>{E(p.get('date', today))}</lastmod></url>" for p in pages)
    (OUT / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>{E(base)}/</loc></url>{sm}</urlset>')
    (OUT / "CNAME").write_text(base.split("//")[1] + "\n")
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {base}/sitemap.xml\n")
    if site.get("indexnow_key"):
        (OUT / f"{site['indexnow_key']}.txt").write_text(site["indexnow_key"])
    print(f"built {len(pages)} pages into site/")

if __name__ == "__main__":
    main()
