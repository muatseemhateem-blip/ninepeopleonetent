"""Fetch Google Trends 'trending now' RSS for every country in config/countries.json and
append every trend not seen before to data/candidates.json as "unscreened".

write_pages.py then screens them (one cheap claude-haiku-5-5 call per country, looking for
an honest angle to the family's story) and writes pages for the ones that have one. The
screening lives there because only that step gets the API key in the workflow."""
import json, re, subprocess, sys, time, urllib.request, xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NS = {"ht": "https://trends.google.com/trending/rss"}
UA = "Mozilla/5.0 (trend-pages bot)"



def restore_pending():
    """Each run starts from main, but state and unmerged pages live on the open review
    branch until it is merged. Carry them over so trends are not re-checked (and paid for)
    every run and pages written earlier stay in the pull request."""
    try:
        subprocess.run(["git", "fetch", "--depth=1", "origin", "new-pages"], cwd=ROOT, check=True, capture_output=True)
        subprocess.run(["git", "checkout", "FETCH_HEAD", "--", "data"], cwd=ROOT, check=True, capture_output=True)
        # Only bring over pages main doesn't have yet, so edits made on main are never reverted.
        names = subprocess.run(["git", "ls-tree", "-r", "--name-only", "FETCH_HEAD", "content/pages"],
                               cwd=ROOT, check=True, capture_output=True, text=True).stdout.split()
        missing = [n for n in names if not (ROOT / n).exists()]
        if missing:
            subprocess.run(["git", "checkout", "FETCH_HEAD", "--", *missing], cwd=ROOT, check=True, capture_output=True)
        print("restored state from review branch")
    except subprocess.CalledProcessError:
        print("no review branch; starting from main")

def matches(keyword, text):
    # Match at a word start, so "aid" does not hit "said" but "palestin" still hits "palestinian".
    return re.search(r"(?<!\w)" + re.escape(keyword.lower()), text) is not None

def fetch(geo):
    req = urllib.request.Request(f"https://trends.google.com/trending/rss?geo={geo}", headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        return ET.fromstring(r.read())

def items(root):
    for it in root.iter("item"):
        news = [{
            "title": (n.findtext("ht:news_item_title", "", NS) or "").strip(),
            "url": (n.findtext("ht:news_item_url", "", NS) or "").strip(),
            "source": (n.findtext("ht:news_item_source", "", NS) or "").strip(),
        } for n in it.findall("ht:news_item", NS)]
        yield {
            "trend": (it.findtext("title") or "").strip(),
            "traffic": (it.findtext("ht:approx_traffic", "", NS) or "").strip(),
            "pubDate": (it.findtext("pubDate") or "").strip(),
            "news": news,
        }

def main():
    restore_pending()
    countries = json.loads((ROOT / "config/countries.json").read_text())
    cand_path = ROOT / "data/candidates.json"
    seen_path = ROOT / "data/seen.json"
    cands = json.loads(cand_path.read_text()) if cand_path.exists() else []
    seen = set(json.loads(seen_path.read_text())) if seen_path.exists() else set()
    now = datetime.now(timezone.utc).isoformat(timespec="minutes")
    added = 0
    for c in countries:
        try:
            root = fetch(c["geo"])
        except Exception as e:
            print(f"[{c['geo']}] fetch failed: {e}", file=sys.stderr)
            continue
        for t in items(root):
            key = f"{c['geo']}|{t['trend'].lower()}"
            if key in seen:
                continue
            seen.add(key)
            cands.append({**t, "news": t["news"][:3], "geo": c["geo"], "lang": c["lang"],
                          "country": c["name"], "found_at": now, "status": "unscreened"})
            added += 1
        time.sleep(1)
    cands = cands[-3000:]
    cand_path.write_text(json.dumps(cands, ensure_ascii=False, indent=1))
    seen_path.write_text(json.dumps(sorted(seen)[-5000:], ensure_ascii=False))
    print(f"{added} new trends to screen")

if __name__ == "__main__":
    main()
