"""Submit every page URL to IndexNow (Bing, Yandex, Seznam, Naver...) after a deploy.
Google picks pages up through sitemap.xml submitted once in Search Console."""
import json, urllib.request
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
site = json.loads((ROOT / "config/site.json").read_text())
if site.get("indexnow_key"):
    base = site["base_url"].rstrip("/")
    urls = [f"{base}/{json.loads(f.read_text())['slug']}/" for f in (ROOT / "content/pages").rglob("*.json")]
    body = json.dumps({"host": base.split("//")[1], "key": site["indexnow_key"], "urlList": urls}).encode()
    req = urllib.request.Request("https://api.indexnow.org/indexnow", data=body, headers={"content-type": "application/json"})
    print(urllib.request.urlopen(req, timeout=30).status)
