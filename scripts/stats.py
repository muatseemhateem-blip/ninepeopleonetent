"""Daily report to Telegram: visits, donate clicks, new pages, AI cost, GoFundMe.
Secrets: TELEGRAM_BOT_TOKEN (required), GOATCOUNTER_TOKEN (optional).
Chat id is found automatically after you send /start to the bot."""
import json, os, re, urllib.request, urllib.parse
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPO = os.environ.get("GITHUB_REPOSITORY", "muatseemhateem-blip/ninepeopleonetent")
site = json.loads((ROOT / "config/site.json").read_text())
GC, GCT, TG = site.get("goatcounter"), os.environ.get("GOATCOUNTER_TOKEN"), os.environ["TELEGRAM_BOT_TOKEN"]
day = (datetime.now(timezone(timedelta(hours=2))) - timedelta(days=1)).date()
D = day.isoformat()

def get(url, headers={}):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", **headers})
    return urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "ignore")

def gc(path, start, **q):
    q.update(start=f"{start}T00:00:00Z", end=f"{D}T23:59:59Z")
    return json.loads(get(f"https://{GC}.goatcounter.com/api/v0/{path}?{urllib.parse.urlencode(q)}",
                          {"Authorization": f"Bearer {GCT}", "Content-Type": "application/json"}))

def visits(start):
    hits = gc("stats/hits", start, limit=100).get("hits", [])
    top = lambda p: [(s["name"] or "direct", s["count"]) for s in gc(f"stats/{p}", start, limit=3)["stats"]]
    return {"visitors": gc("stats/total", start)["total"],
            "clicks": sum(h["count"] for h in hits if h.get("event") and "donate" in h["path"]),
            "countries": top("locations"), "sources": top("toprefs")}

def branch_json(path):
    out = {}
    for b in ("main", "new-pages"):
        try: out[b] = json.loads(get(f"https://raw.githubusercontent.com/{REPO}/{b}/{path}"))
        except Exception: pass
    return out.get("new-pages") or out.get("main")

def gofundme():
    try:
        t = get("https://gofund.me/2ab11a01f")
        m = re.search(r'"currentAmount"\s*:\s*\{[^}]*?"amount"\s*:\s*([\d.]+)', t) or re.search(r'"current_amount"\s*:\s*([\d.]+)', t)
        return float(m.group(1)) if m else None
    except Exception: return None

r = {"date": D}
if GC and GCT:
    try: r["day"], r["week"] = visits(D), visits((day - timedelta(days=6)).isoformat())
    except Exception as e: r["gc_error"] = str(e)[:80]
u = (branch_json("data/usage.json") or {}).get("days", {}).get(D, {})
r["usage"] = {k: u.get(k, 0) for k in ("written", "rejected", "calls", "cost_usd")}
r["live_pages"] = len(list((ROOT / "content/pages").rglob("*.json")))
try: r["open_prs"] = len(json.loads(get(f"https://api.github.com/repos/{REPO}/pulls?state=open")))
except Exception: r["open_prs"] = None
r["gofundme"] = gofundme()

hist_f = ROOT / "stats/history.json"; hist_f.parent.mkdir(exist_ok=True)
hist = json.loads(hist_f.read_text()) if hist_f.exists() else {}
hist[D] = r; hist_f.write_text(json.dumps(hist, ensure_ascii=False, indent=1, sort_keys=True))
prev = hist.get((day - timedelta(days=1)).isoformat(), {})

def delta(now, before):
    return "" if before in (None, "") or now is None else f" ({'+' if now >= before else ''}{now - before:g})"

L = [f"📊 تقرير يوم {D}", ""]
if "day" in r:
    d, w = r["day"], r["week"]
    L += [f"👀 الزوار: {d['visitors']}{delta(d['visitors'], prev.get('day', {}).get('visitors'))}",
          f"💚 كبسات زر التبرع: {d['clicks']}{delta(d['clicks'], prev.get('day', {}).get('clicks'))}",
          f"📅 آخر 7 أيام: {w['visitors']} زائر، {w['clicks']} كبسة تبرع",
          "🌍 الدول: " + ("، ".join(f"{n} {c}" for n, c in d["countries"]) or "—"),
          "🔗 من وين: " + ("، ".join(f"{n} {c}" for n, c in d["sources"]) or "—")]
else:
    L.append("👀 عدّاد الزوار لسا مش مركّب" + (f" ({r['gc_error']})" if "gc_error" in r else ""))
g = r["gofundme"]
L.append(f"💰 المجموع على GoFundMe: {g:g}{delta(g, prev.get('gofundme'))}" if g is not None
         else "💰 GoFundMe: افتح الرابط وشوف المبلغ https://gofund.me/2ab11a01f")
us = r["usage"]
L += ["", f"📝 صفحات جديدة انكتبت: {us['written']} (انرفض {us['rejected']} ترند مش مناسب)",
      f"🌐 صفحات منشورة على الموقع: {r['live_pages']}",
      f"⏳ بانتظار موافقتك: {r['open_prs'] if r['open_prs'] is not None else '?'} — https://github.com/{REPO}/pulls",
      f"🤖 تكلفة الذكاء الاصطناعي: ${us['cost_usd']:g}"]
text = "\n".join(L)
print(text)

chat_f = ROOT / "stats/telegram_chat.txt"
chat = os.environ.get("TELEGRAM_CHAT_ID") or (chat_f.read_text().strip() if chat_f.exists() else "")
if not chat:
    ups = json.loads(get(f"https://api.telegram.org/bot{TG}/getUpdates"))["result"]
    ids = [x["message"]["chat"]["id"] for x in ups if "message" in x]
    if not ids: raise SystemExit("Send /start to your bot in Telegram, then run this again.")
    chat = str(ids[-1]); chat_f.write_text(chat)
def tg_text(msg):
    urllib.request.urlopen(urllib.request.Request(f"https://api.telegram.org/bot{TG}/sendMessage",
        data=urllib.parse.urlencode({"chat_id": chat, "text": msg, "disable_web_page_preview": "true"}).encode()), timeout=30)
tg_text(text)
try:
    import sys; sys.path.insert(0, str(ROOT / "scripts")); import shots
    if not shots.run(ROOT, TG, chat, site["base_url"].rstrip("/"), header=tg_text):
        tg_text("📸 ما في صفحات جديدة اليوم")
except Exception as e:
    tg_text(f"📸 ما قدرت أصوّر الصفحات اليوم: {str(e)[:150]}")
