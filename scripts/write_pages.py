"""For each new candidate trend, ask Claude to either reject it or write a page JSON
following WRITING_RULES.md, using only story/facts.json. New pages are written with
status "live" into content/pages/<lang>/ and land in a pull request for approval."""
import json, os, re, sys, urllib.request
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MODEL = os.environ.get("CLAUDE_MODEL", "claude-sonnet-5-5")
KEY = os.environ.get("ANTHROPIC_API_KEY")
MAX_PAGES = int(os.environ.get("MAX_PAGES_PER_RUN", "6"))

def ask(prompt):
    body = json.dumps({"model": MODEL, "max_tokens": 4000,
                       "messages": [{"role": "user", "content": prompt}]}).encode()
    req = urllib.request.Request("https://api.anthropic.com/v1/messages", data=body, headers={
        "x-api-key": KEY, "anthropic-version": "2023-06-01", "content-type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as r:
        out = json.loads(r.read())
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
    made = 0
    for c in cands:
        if c.get("status") != "new" or made >= MAX_PAGES:
            continue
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

Task: if the trend is not genuinely related (rule 1), or a page on the same topic and language already exists (rule 6), answer exactly {{"reject": "<short reason>"}}.
Otherwise answer with ONE page JSON in language "{c['lang']}" with the same keys as the example. slug = "{c['lang']}/<short-ascii-kebab-topic>", geo = "{c['geo']}", type = "trend", status = "live", date = "{date.today().isoformat()}", trend = the trend title. The news block must use one of the trend's news items (its url, source and a summary of only its headline). Answer with JSON only."""
        try:
            txt = ask(prompt)
            data = json.loads(re.search(r"\{.*\}", txt, re.S).group(0))
        except Exception as e:
            print("writer error:", e, file=sys.stderr); continue
        if "reject" in data:
            c["status"] = "rejected"; c["reason"] = data["reject"]; continue
        slug = data.get("slug", "")
        if not re.fullmatch(r"[a-z]{2}/[a-z0-9-]{3,80}", slug):
            c["status"] = "rejected"; c["reason"] = "bad slug"; continue
        out = ROOT / "content/pages" / f"{slug}.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(data, ensure_ascii=False, indent=1))
        c["status"] = "written"; c["page"] = slug; made += 1
        existing.append(f"{slug}.json")
    cpath.write_text(json.dumps(cands, ensure_ascii=False, indent=1))
    print(f"wrote {made} pages")

if __name__ == "__main__":
    main()
