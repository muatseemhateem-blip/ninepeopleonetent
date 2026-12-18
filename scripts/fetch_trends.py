"""Fetch Google Trends 'trending now' RSS for every country in config/countries.json,
screen every new trend for an honest angle to the family's story, and append the ones
that have one to data/candidates.json for the page writer.

Stage 1 is a cheap screen: one claude-haiku-5-5 call per country per run looks at all new
trends at once (keyword match is the fallback when no API key is set). Stage 2 (the
writer, see WRITING_RULES.md) must still confirm the angle is honest, or reject it."""
import json, os, re, subprocess, sys, time, urllib.request, xml.etree.ElementTree as ET
from datetime import date, datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NS = {"ht": "https://trends.google.com/trending/rss"}
UA = "Mozilla/5.0 (trend-pages bot)"
KEY = os.environ.get("ANTHROPIC_API_KEY")
SCREEN_MODEL = os.environ.get("SCREEN_MODEL", "claude-haiku-5-5")
DAILY_SCREEN_LIMIT = int(os.environ.get("DAILY_SCREEN_LIMIT", "300"))
PRICE_IN, PRICE_OUT = 0.10, 0.50  # USD per million tokens, claude-haiku-5-5 (prompts under 100K)

SCREEN_PROMPT = """You pick Google Trends topics that a family's donation page can honestly connect to.
The family: nine people sharing one torn tent in Gaza through the winter, displaced eight times,
home in Rafah destroyed, little food or clean water, a sister with a serious kidney condition,
a grandmother who needs constant care.

Keep a trend only if a reader searching it could honestly be moved by this story, for example:
winter, cold, storms, rain or floods anywhere; homes lost, displacement, refugees, camps;
Gaza, Palestine, the Middle East, ceasefire, humanitarian aid; Christmas, Ramadan, Eid,
Giving Tuesday, New Year and other giving moments; charity, donations, crowdfunding;
kidney disease, organ health, caring for elderly parents, family hardship; food prices, hunger,
water. Reject sports, celebrities, entertainment, gaming, business, tech and local politics
unless the trend itself is about one of the themes above.

Country: {country}. Trends (index: title | news headlines):
{lines}

Answer with JSON only: {{"keep": [{{"i": <index>, "angle": "<one short honest link>"}}]}}"""

def restore_pending():
    """Each run starts from main, but state and unmerged pages live on the open review
    branch until it is merged. Carry them over so trends are not re-checked (and paid for)
    every run and pages written earlier stay in the pull request."""
    try:
        subprocess.run(["git", "fetch", "--depth=1", "origin", "new-pages"], cwd=ROOT, check=True, capture_output=True)
        subprocess.run(["git", "checkout", "FETCH_HEAD", "--", "data", "content/pages"], cwd=ROOT, check=True, capture_output=True)
        print("restored state from review branch")
    except subprocess.CalledProcessError:
        print("no review branch; starting from main")

def matches(keyword, text):
    # Match at a word start, so "aid" does not hit "said" but "palestin" still hits "palestinian".
    return re.search(r"(?<!\w)" + re.escape(keyword.lower()), text) is not None

def screen(country, trends, usage):
    """Return {index: angle} for trends with an honest angle, or None if screening failed."""
    lines = "\n".join(f"{i}: {t['trend']} | " + " / ".join(n["title"] for n in t["news"][:3])
                      for i, t in enumerate(trends))
    body = json.dumps({"model": SCREEN_MODEL, "max_tokens": 2000,
                       "output_config": {"effort": "low"},
                       "messages": [{"role": "user", "content": SCREEN_PROMPT.format(country=country, lines=lines)}]}).encode()
    req = urllib.request.Request("https://api.anthropic.com/v1/messages", data=body, headers={
        "x-api-key": KEY, "anthropic-version": "2023-06-01", "content-type": "application/json"})
    day = usage["days"].setdefault(date.today().isoformat(), {})
    day["screen_calls"] = day.get("screen_calls", 0) + 1
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            out = json.loads(r.read())
    except Exception as e:
        print(f"[{country}] screen failed: {e}", file=sys.stderr)
        return None
    u = out.get("usage", {})
    cost = (u.get("input_tokens", 0) * PRICE_IN + u.get("output_tokens", 0) * PRICE_OUT) / 1e6
    day["screen_cost_usd"] = round(day.get("screen_cost_usd", 0.0) + cost, 4)
    txt = "".join(b.get("text", "") for b in out.get("content", []))
    try:
        keep = json.loads(re.search(r"\{.*\}", txt, re.S).group(0)).get("keep", [])
        return {int(k["i"]): str(k.get("angle", ""))[:200] for k in keep if 0 <= int(k["i"]) < len(trends)}
    except Exception as e:
        print(f"[{country}] screen parse failed: {e}", file=sys.stderr)
        return None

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
    usage_path = ROOT / "data/usage.json"
    usage = json.loads(usage_path.read_text()) if usage_path.exists() else {"days": {}}
    seen = set(json.loads(seen_path.read_text())) if seen_path.exists() else set()
    now = datetime.now(timezone.utc).isoformat(timespec="minutes")
    added = 0
    for c in countries:
        try:
            root = fetch(c["geo"])
        except Exception as e:
            print(f"[{c['geo']}] fetch failed: {e}", file=sys.stderr)
            continue
        fresh = [t for t in items(root) if f"{c['geo']}|{t['trend'].lower()}" not in seen]
        if not fresh:
            continue
        screened = (usage["days"].get(date.today().isoformat(), {}).get("screen_calls", 0)
                    < DAILY_SCREEN_LIMIT) and KEY
        angles = screen(c["name"], fresh, usage) if screened else None
        if angles is None:
            if screened:
                continue  # screening failed: leave these unseen so the next run tries again
            angles = {}
            for i, t in enumerate(fresh):  # no key or daily limit reached: keyword fallback
                hay = " ".join([t["trend"]] + [n["title"] for n in t["news"]]).lower()
                hits = [k for k in c["keywords"] if matches(k, hay)]
                if hits:
                    angles[i] = "keywords: " + ", ".join(hits)
        for i, t in enumerate(fresh):
            seen.add(f"{c['geo']}|{t['trend'].lower()}")
            if i in angles:
                cands.append({**t, "geo": c["geo"], "lang": c["lang"], "country": c["name"],
                              "matched": angles[i], "found_at": now, "status": "new"})
                added += 1
        time.sleep(1)
    cands = cands[-500:]
    cand_path.write_text(json.dumps(cands, ensure_ascii=False, indent=1))
    seen_path.write_text(json.dumps(sorted(seen)[-5000:], ensure_ascii=False))
    usage_path.write_text(json.dumps(usage, ensure_ascii=False, indent=1))
    print(f"{added} new trends with an honest angle")

if __name__ == "__main__":
    main()
