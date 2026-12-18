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
    example = next((ROOT / "content/pages/de").glob("*.json")).read_text()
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
