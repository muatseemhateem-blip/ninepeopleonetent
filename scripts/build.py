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
_I = lambda d: f'<svg viewBox="0 0 24 24" aria-hidden="true">{d}</svg>'
# food, water, medicine, tent, winter, safe way out (same order as the needs lists)
ICONS = [_I('<path d="M3 11h18a9 9 0 0 1-18 0zM8 4c0 2 2 2 2 4M12 3c0 2 2 2 2 4"/>'),
         _I('<path d="M12 3s6 7 6 11a6 6 0 0 1-12 0c0-4 6-11 6-11z"/>'),
         _I('<rect x="3" y="8" width="18" height="8" rx="4" transform="rotate(-45 12 12)"/><path d="m9 9 6 6"/>'),
         _I('<path d="M2 21 12 4l10 17zM12 4v17M8 21l4-6 4 6"/>'),
         _I('<path d="M12 2v20M4 6l16 12M20 6 4 18"/>'),
         _I('<path d="M5 21V4h9l-1 4h6v8h-8l1-4H5"/>')]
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
    stats = "".join(f'<div style="--d:{i * 120}ms"><b>{E(n)}</b><span>{E(t)}</span></div>' for i, (n, t) in enumerate(p["stats"]))
    story = "".join(f"<p>{E(x)}</p>" for x in p["story"])
    needs = "".join(f"<li>{E(x)}</li>" for x in p["needs"])
    news = ""
    if p.get("news"):
        n = p["news"]
        news = (f'<section class="news"><div class="w rv"><h2>{E(n["heading"])}</h2><p>{E(n["summary"])}</p>'
                f'<p class="src">{E(n["source_label"])}: <a href="{E(n["url"])}" rel="nofollow noopener">{E(n["source"])}</a>, {E(n["date"])}</p></div></section>')
    tears = ""
    t = facts.get("tent_tears")
    if t and p.get("tears_heading"):
        imgs = "".join(f'<img src="/img/{E(x)}" alt="{E(p["tears_caption"])}" loading="lazy">' for x in t["photos"][1:])
        tears = (f'<section class="tent"><div class="w"><h2 class="rv">{E(p["tears_heading"])}</h2><p class="cap rv">{E(p["tears_caption"])}</p><div class="tears rv">'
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
    person = '<svg viewBox="0 0 24 40" aria-hidden="true"><circle cx="12" cy="7" r="6"/><path d="M2 40V23c0-6 4-9 10-9s10 3 10 9v17z"/></svg>'
    people = "".join(f'<i style="--d:{i * 90}ms">{person}</i>' for i in range(9))
    needs_html = "".join(f'<li class="rv"><span class="ic">{ICONS[i] if i < len(ICONS) else ICONS[-1]}</span>{E(x)}</li>'
                         for i, x in enumerate(p["needs"]))
    hero_img = f"/img/{E(photo['file'])}"
    return f"""<!DOCTYPE html>
<html lang="{E(p['lang'])}" dir="{'rtl' if p['lang'] in RTL else 'ltr'}">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{E(p['title'])}</title>
<meta name="description" content="{E(p['description'])}">
<meta name="theme-color" content="#0e1720">
<link rel="canonical" href="{E(url)}">{alt}
<meta property="og:type" content="article"><meta property="og:title" content="{E(p['title'])}">
<meta property="og:description" content="{E(p['description'])}"><meta property="og:url" content="{E(url)}">
<meta property="og:site_name" content="{E(site['site_name'])}"><meta property="og:locale" content="{E(LOCALE.get(p['lang'], p['lang']))}">
<meta property="og:image" content="{E(site['base_url'].rstrip('/'))}{hero_img}">
<meta property="og:image:width" content="1000"><meta property="og:image:height" content="750"><meta property="og:image:alt" content="{E(photo['alt'])}">
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{E(p['title'])}">
<meta name="twitter:description" content="{E(p['description'])}"><meta name="twitter:image" content="{E(site['base_url'].rstrip('/'))}{hero_img}">
<script type="application/ld+json">{ld}</script>
<link rel="preload" as="image" href="{hero_img}">
<link rel="stylesheet" href="/style.css">
</head>
<body>
<header class="hero" style="--img:url('{hero_img}')">
 <div class="rain" aria-hidden="true"></div>
 <div class="w hero-in">
  <p class="kicker"><span class="dot"></span>Gaza · {E(p.get('date', ''))[:4] or '2026'}</p>
  <h1>{E(p['h1'])}</h1>
  <p class="lead">{E(p['lead'])}</p>
  {f'<p class="urgent">{E(p["urgency"])}</p>' if p.get("urgency") else ''}
  <a class="btn glow" data-goatcounter-click="donate-top" href="{E(donate)}">{E(p['cta'])} <span aria-hidden="true">→</span></a>
  <p class="trust"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2 4 5v6c0 5 3.4 9.4 8 11 4.6-1.6 8-6 8-11V5z"/></svg>{E(p['trust'])}</p>
 </div>
 <a class="scroll" href="#nine" aria-label="↓"><span></span></a>
</header>
<section class="nine" id="nine"><div class="w">
 <div class="people" aria-label="9">{people}</div>
 <div class="stats">{stats}</div>
</div></section>
{tears}
{news}
<section class="story"><div class="w cols">
 <article class="letter rv"><h2>{E(p['story_heading'])}</h2>{story}</article>
 {f'<figure class="portrait rv"><img src="/img/{E(photo2["file"])}" alt="{E(photo2["alt"])}" loading="lazy" width="750" height="1000"></figure>' if photo2 else ''}
</div></section>
<section class="quote" style="--img:url('{hero_img}')"><div class="w">
 <blockquote class="rv">{E(p['quote'])}<cite>Muatsem</cite></blockquote>
 <a class="btn glow" data-goatcounter-click="donate-story" href="{E(donate)}">{E(p['cta'])} <span aria-hidden="true">→</span></a>
</div></section>
<section class="needs-sec"><div class="w">
 <h2 class="rv">{E(p['needs_heading'])}</h2>
 <ul class="needs">{needs_html}</ul>
 <div class="final rv">
  <a class="btn big glow" data-goatcounter-click="donate-bottom" href="{E(donate)}">{E(p['cta2'])}</a>
  <p class="trust dark">{E(p['trust'])}</p>
 </div>
 <div class="share-box rv">
  <p>{E(p['share_label'])}</p>
  <div class="share">
   <a class="wa" href="https://wa.me/?text={q}">WhatsApp</a>
   <a class="fb" href="https://www.facebook.com/sharer/sharer.php?u={quote(url)}">Facebook</a>
   <a class="x" href="https://twitter.com/intent/tweet?text={q}">X</a>
   <a class="tg" href="https://t.me/share/url?url={quote(url)}&text={quote(p['share_text'])}">Telegram</a>
  </div>
 </div>
</div></section>
{extra}
<footer><div class="w">{E(p['footer'])}</div></footer>
<div class="sticky" id="sticky"><span>{E(p.get('sticky_text') or p['h1'])}</span><a class="btn" data-goatcounter-click="donate-sticky" href="{E(donate)}">{E(p.get('sticky_cta') or p['cta'])}</a></div>
<script>(function(){{var s=document.getElementById('sticky'),b=document.querySelector('.hero .btn');
if('IntersectionObserver'in window){{if(b)new IntersectionObserver(function(e){{s.classList.toggle('on',!e[0].isIntersecting)}}).observe(b);
var o=new IntersectionObserver(function(es){{es.forEach(function(e){{if(e.isIntersecting){{e.target.classList.add('in');o.unobserve(e.target)}}}})}},{{rootMargin:'0px 0px -8% 0px'}});
document.querySelectorAll('.rv,.people,.stats').forEach(function(el){{o.observe(el)}});document.documentElement.classList.add('js')}}else s.classList.add('on')}})();</script>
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
    shutil.copytree(ROOT / "templates/fonts", OUT / "fonts")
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
