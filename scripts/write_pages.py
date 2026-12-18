"""For each new candidate trend, ask Claude to either reject it or write a page JSON
following WRITING_RULES.md, using only story/facts.json. New pages are written with
status "live" into content/pages/<lang>/ and land in a pull request for approval."""
import json, os, re, sys, urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MODEL = os.environ.get("CLAUDE_MODEL", "claude-sonnet-5-5")
KEY = os.environ.get("ANTHROPIC_API_KEY")
MAX_PAGES = int(os.environ.get("MAX_PAGES_PER_RUN", "6"))
# Spend guards: every call costs money, rejections included.
RUN_CALL_LIMIT = int(os.environ.get("RUN_CALL_LIMIT", "4"))
DAILY_CALL_LIMIT = int(os.environ.get("DAILY_CALL_LIMIT", "20"))
MAX_AGE_HOURS = int(os.environ.get("CANDIDATE_MAX_AGE_HOURS", "36"))
PRICE_IN, PRICE_OUT = 2.00, 10.00  # USD per million tokens, claude-sonnet-5-5
LAST_USAGE = {}
SCREEN_MODEL = os.environ.get("SCREEN_MODEL", "claude-haiku-5-5")
DAILY_SCREEN_LIMIT = int(os.environ.get("DAILY_SCREEN_LIMIT", "300"))
SCREEN_PRICE_IN, SCREEN_PRICE_OUT = 0.10, 0.50  # USD per million tokens, claude-haiku-5-5 (prompts under 100K)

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
    cost = (u.get("input_tokens", 0) * SCREEN_PRICE_IN + u.get("output_tokens", 0) * SCREEN_PRICE_OUT) / 1e6
    day["screen_cost_usd"] = round(day.get("screen_cost_usd", 0.0) + cost, 4)
    txt = "".join(b.get("text", "") for b in out.get("content", []))
    try:
        keep = json.loads(re.search(r"\{.*\}", txt, re.S).group(0)).get("keep", [])
        return {int(k["i"]): str(k.get("angle", ""))[:200] for k in keep if 0 <= int(k["i"]) < len(trends)}
    except Exception as e:
        print(f"[{country}] screen parse failed: {e}", file=sys.stderr)
        return None

def screen_all(cands, usage, countries):
    """Turn "unscreened" candidates into "new" (honest angle found) or "skipped"."""
    keywords = {c["geo"]: c["keywords"] for c in countries}
    by_geo = {}
    for c in cands:
        if c.get("status") == "unscreened":
            by_geo.setdefault(c["geo"], []).append(c)
    for geo, group in by_geo.items():
        for chunk in (group[i:i + 40] for i in range(0, len(group), 40)):
            day = usage["days"].get(date.today().isoformat(), {})
            angles = None
            if day.get("screen_calls", 0) < DAILY_SCREEN_LIMIT:
                angles = screen(chunk[0]["country"], chunk, usage)
                if angles is None:
                    continue  # failed: stays unscreened, retried next run
            else:  # daily screening limit reached: fall back to the keyword list
                angles = {}
                for i, c in enumerate(chunk):
                    hay = " ".join([c["trend"]] + [n["title"] for n in c["news"]]).lower()
                    hits = [k for k in keywords.get(geo, []) if re.search(r"(?<!\w)" + re.escape(k.lower()), hay)]
                    if hits:
                        angles[i] = "keywords: " + ", ".join(hits)
            for i, c in enumerate(chunk):
                if i in angles:
                    c["status"] = "new"; c["matched"] = angles[i]
                else:
                    c["status"] = "skipped"


def ask(prompt):
    body = json.dumps({"model": MODEL, "max_tokens": 4000,
                       "messages": [{"role": "user", "content": prompt}]}).encode()
    req = urllib.request.Request("https://api.anthropic.com/v1/messages", data=body, headers={
        "x-api-key": KEY, "anthropic-version": "2023-06-01", "content-type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as r:
        out = json.loads(r.read())
    LAST_USAGE.clear(); LAST_USAGE.update(out.get("usage", {}))
    return "".join(b.get("text", "") for b in out["content"])

def main():
    if not KEY:
        print("ANTHROPIC_API_KEY not set; skipping page writing"); return
    rules = (ROOT / "WRITING_RULES.md").read_text()
    facts = (ROOT / "story/facts.json").read_text()
    # The example must be a trend page (it has the news block the writer has to fill).
    example = next(f for f in sorted((ROOT / "content/pages").rglob("*.json"))
                   if '"news"' in f.read_text()).read_text()
    existing = sorted(str(p.relative_to(ROOT / "content/pages")) for p in (ROOT / "content/pages").rglob("*.json"))
    cpath = ROOT / "data/candidates.json"
    cands = json.loads(cpath.read_text()) if cpath.exists() else []
    upath = ROOT / "data/usage.json"
    usage = json.loads(upath.read_text()) if upath.exists() else {"days": {}}
    today = date.today().isoformat()
    day = usage["days"].setdefault(today, {})
    for k, v in {"calls": 0, "input_tokens": 0, "output_tokens": 0, "cost_usd": 0.0,
                 "written": 0, "rejected": 0, "errors": 0}.items():
        day.setdefault(k, v)
    cutoff = datetime.now(timezone.utc) - timedelta(hours=MAX_AGE_HOURS)
    for c in cands:  # drop old unscreened trends before paying to screen them
        try:
            if c.get("status") == "unscreened" and datetime.fromisoformat(c["found_at"]) < cutoff:
                c["status"] = "expired"
        except (KeyError, ValueError):
            pass
    screen_all(cands, usage, json.loads((ROOT / "config/countries.json").read_text()))
    made = calls = 0
    for c in cands:
        if c.get("status") != "new" or made >= MAX_PAGES:
            continue
        try:
            stale = datetime.fromisoformat(c["found_at"]) < cutoff
        except (KeyError, ValueError):
            stale = False
        if stale:
            c["status"] = "expired"; continue
        if calls >= RUN_CALL_LIMIT or day["calls"] >= DAILY_CALL_LIMIT:
            break
        calls += 1; day["calls"] += 1
        prompt = f"""You write donation landing pages for one family's GoFundMe.

RULES:
{rules}

FAMILY FACTS (the only facts you may use about the family):
{facts}

TREND (from Google Trends, country {c['country']} / {c['geo']}, language {c['lang']}):
{json.dumps(c, ensure_ascii=False, indent=1)}

EXISTING PAGES: {existing}

EXAMPLE PAGE JSON (same schema, German):
{example}

Task: if the trend has no honest angle to the family's story (rule 1), or a page on the same topic and language already exists (rule 6), answer exactly {{"reject": "<short reason>"}}.
Otherwise answer with ONE page JSON in language "{c['lang']}" with the same keys as the example. slug = "{c['lang']}/<short-ascii-kebab-topic>", geo = "{c['geo']}", type = "trend", status = "live", date = "{date.today().isoformat()}", trend = the trend title. The news block must use one of the trend's news items (its url, source and a summary of only its headline). Answer with JSON only."""
        try:
            LAST_USAGE.clear()
            txt = ask(prompt)
            data = json.loads(re.search(r"\{.*\}", txt, re.S).group(0))
        except Exception as e:
            day["errors"] += 1
            print("writer error:", e, file=sys.stderr); continue
        finally:
            tin, tout = LAST_USAGE.get("input_tokens", 0), LAST_USAGE.get("output_tokens", 0)
            day["input_tokens"] += tin; day["output_tokens"] += tout
            day["cost_usd"] = round(day["cost_usd"] + (tin * PRICE_IN + tout * PRICE_OUT) / 1e6, 4)
        if "reject" in data:
            day["rejected"] += 1
            c["status"] = "rejected"; c["reason"] = data["reject"]; continue
        slug = data.get("slug", "")
        if not re.fullmatch(r"[a-z]{2}/[a-z0-9-]{3,80}", slug):
            c["status"] = "rejected"; c["reason"] = "bad slug"; continue
        out = ROOT / "content/pages" / f"{slug}.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(data, ensure_ascii=False, indent=1))
        c["status"] = "written"; c["page"] = slug; made += 1; day["written"] += 1
        existing.append(f"{slug}.json")
    cpath.write_text(json.dumps(cands, ensure_ascii=False, indent=1))
    upath.write_text(json.dumps(usage, ensure_ascii=False, indent=1))
    print(f"wrote {made} pages; {calls} calls this run; today {day['calls']}/{DAILY_CALL_LIMIT} calls, ${day['cost_usd']}")

if __name__ == "__main__":
    main()
