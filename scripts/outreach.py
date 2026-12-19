"""Supporters radar: every day find new organisations with a PUBLIC contact address
(OpenStreetMap), send each one honest personal email from Muatsem's Gmail, at most
15 emails a day, one follow-up after 7 days without reply, never again after that.
Anyone who replies is never emailed automatically again. Report goes to Telegram.

Secrets: TELEGRAM_BOT_TOKEN, GMAIL_ADDRESS, GMAIL_APP_PASSWORD.
Without the Gmail secrets it runs as a preview: nothing is sent, samples go to Telegram."""
import email, imaplib, json, os, random, re, smtplib, sys, time, urllib.parse, urllib.request
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from email.utils import make_msgid, formatdate, getaddresses, parseaddr
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import outreach_text as TX

DATA = ROOT / "data/outreach"
DATA.mkdir(parents=True, exist_ok=True)
PER_DAY = 15            # agreed limit, do not raise
FOLLOW_AFTER = 7        # days
FREEMAIL = {"gmail.com", "googlemail.com", "hotmail.com", "outlook.com", "live.com", "yahoo.com", "yahoo.fr",
            "yahoo.de", "gmx.de", "gmx.net", "web.de", "t-online.de", "icloud.com", "aol.com", "orange.fr",
            "free.fr", "hotmail.fr", "hotmail.de", "libero.it", "hotmail.co.uk", "btinternet.com", "msn.com"}
COUNTRIES = {"DE": "de", "AT": "de", "CH": "de", "NL": "nl", "BE": "fr", "FR": "fr", "GB": "en", "IE": "en",
             "ES": "es", "IT": "it", "SE": "en", "DK": "en", "NO": "en", "US": "en", "CA": "en", "LU": "fr"}
CATEGORIES = ["mosque", "business", "community", "mosque", "business", "church"]
OVERPASS = ["https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter",
            "https://maps.mail.ru/osm/tools/overpass/api/interpreter"]
EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+'-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
NAMES = "arab|palest|paläst|islam|muslim|syri|leban|liban|jordan|árabe|arabisch|arabe|moslim|musulman"
STOP_WORDS = {"no", "nein", "non", "nee", "stop", "unsubscribe", "remove", "abmelden", "لا", "no gracias",
              "no thanks", "no thank you", "nein danke", "non merci", "nee dank u"}

now = datetime.now(timezone.utc)
today = now.date().isoformat()
site = json.loads((ROOT / "config/site.json").read_text())
facts = json.loads((ROOT / "story/facts.json").read_text())
DONATE, SITE = facts["donate_url"], site["base_url"].rstrip("/")
GUSER, GPASS = os.environ.get("GMAIL_ADDRESS", "").strip(), os.environ.get("GMAIL_APP_PASSWORD", "").replace(" ", "")
LIVE = bool(GUSER and GPASS) and os.environ.get("DRY_RUN") != "1"


def load(name, default):
    p = DATA / name
    return json.loads(p.read_text()) if p.exists() else default


def save(name, obj):
    (DATA / name).write_text(json.dumps(obj, ensure_ascii=False, indent=1, sort_keys=True))


contacts = load("contacts.json", {})        # email -> record
queue = load("queue.json", [])              # candidates not yet contacted
state = load("state.json", {"combo": 0, "seen_replies": [], "runs": {}})
dnc_f = DATA / "do_not_contact.txt"
dnc = {l.strip().lower() for l in dnc_f.read_text().splitlines()} if dnc_f.exists() else set()


def domain(e):
    return e.split("@")[-1]


def known(e):
    if e in contacts or e in dnc:
        return True
    d = domain(e)
    return d not in FREEMAIL and any(domain(c) == d for c in contacts) or d in dnc


# ---------- finding new organisations (OpenStreetMap, public addresses only) ----------
def overpass(q):
    body = urllib.parse.urlencode({"data": q}).encode()
    for url in OVERPASS:
        try:
            req = urllib.request.Request(url, data=body, headers={"User-Agent": "ninepeopleonetent-radar/1.0"})
            return json.loads(urllib.request.urlopen(req, timeout=200).read())["elements"]
        except Exception as e:
            print("overpass failed", url, str(e)[:120])
    return []


def query(cc, cat):
    em = '[~"^(contact:)?email$"~"@"]'
    sel = {
        "mosque": f'nwr(area.a)["amenity"="place_of_worship"]["religion"="muslim"]{em};',
        "church": f'nwr(area.a)["amenity"="place_of_worship"]["religion"="christian"]{em};',
        "business": f'nwr(area.a)["amenity"~"^(restaurant|fast_food|cafe)$"]["cuisine"~"arab|lebanese|palestinian|syrian|jordanian|middle_eastern|falafel|shawarma",i]{em};',
        "community": (f'(nwr(area.a)["amenity"~"community_centre|social_facility|social_centre|arts_centre"]["name"~"{NAMES}",i]{em};'
                      f'nwr(area.a)["office"~"association|ngo|charity|foundation"]["name"~"{NAMES}",i]{em};'
                      f'nwr(area.a)["club"]["name"~"{NAMES}",i]{em};);'),
    }[cat]
    q = f'[out:json][timeout:180];area["ISO3166-1"="{cc}"][admin_level=2]->.a;{sel}out tags {600 if cat == "church" else 2000};'
    out = []
    for el in overpass(q):
        t = el.get("tags", {})
        name = (t.get("name") or "").strip()
        raw = t.get("email") or t.get("contact:email") or ""
        addrs = [a.strip().lower().removeprefix("mailto:") for a in re.split(r"[;, ]+", raw) if a.strip()]
        addrs = [a for a in addrs if EMAIL_RE.match(a)]
        if not name or len(name) > 80 or not addrs:
            continue
        out.append({"email": addrs[0], "name": name, "country": cc, "lang": COUNTRIES[cc], "category": cat,
                    "city": t.get("addr:city", ""), "source": f"https://www.openstreetmap.org/{el['type']}/{el['id']}"})
    random.shuffle(out)
    return out


def refill(min_size=40, max_queries=3):
    combos = [(c, k) for k in CATEGORIES for c in COUNTRIES]
    have = {q["email"] for q in queue}
    for _ in range(max_queries):
        if len([q for q in queue if not known(q["email"])]) >= min_size:
            break
        cc, cat = combos[state["combo"] % len(combos)]
        state["combo"] += 1
        new = [c for c in query(cc, cat) if c["email"] not in have and not known(c["email"])]
        print(f"found {len(new)} new in {cc}/{cat}")
        for c in new:
            have.add(c["email"]); queue.append(c)
        time.sleep(5)


# ---------- reading replies and bounces ----------
def check_inbox():
    replies, optouts, bounces = [], [], []
    if not LIVE:
        return replies, optouts, bounces
    by_msgid = {r["msgid"]: e for e, r in contacts.items() if r.get("msgid")}
    by_msgid.update({r.get("follow_msgid"): e for e, r in contacts.items() if r.get("follow_msgid")})
    seen = set(state.get("seen_replies", []))
    since = (now - timedelta(days=40)).strftime("%d-%b-%Y")
    M = imaplib.IMAP4_SSL("imap.gmail.com")
    M.login(GUSER, GPASS)
    M.select("INBOX", readonly=True)
    _, ids = M.search(None, f'(SINCE "{since}")')
    for i in ids[0].split()[-500:]:
        _, d = M.fetch(i, "(BODY.PEEK[HEADER.FIELDS (FROM MESSAGE-ID IN-REPLY-TO REFERENCES)] BODY.PEEK[TEXT]<0.4000>)")
        parts = [x[1] for x in d if isinstance(x, tuple)]
        if not parts:
            continue
        h = email.message_from_bytes(parts[0])
        text = parts[1].decode("utf-8", "ignore") if len(parts) > 1 else ""
        mid = (h.get("Message-ID") or "").strip()
        if mid in seen:
            continue
        sender = parseaddr(h.get("From", ""))[1].lower()
        refs = (h.get("In-Reply-To", "") + " " + h.get("References", "")).split()
        who = next((by_msgid[r] for r in refs if r in by_msgid), None) or (sender if sender in contacts else None)
        if "mailer-daemon" in sender or "postmaster" in sender:
            hit = next((e for e in contacts if e in text.lower() and contacts[e]["status"] in ("sent", "followed")), None)
            if hit:
                contacts[hit]["status"] = "bounced"; bounces.append(hit); seen.add(mid)
            continue
        if not who:
            continue
        seen.add(mid)
        rec = contacts[who]
        first = next((l.strip().lower().strip(".!،,") for l in text.splitlines() if l.strip()), "")
        if first in STOP_WORDS or any(w in text.lower()[:300] for w in ("unsubscribe", "abmelden", "désinscri", "remove me")):
            rec["status"] = "optout"; dnc.add(who); optouts.append(rec["name"])
        elif rec["status"] != "optout":
            rec["status"] = "replied"; replies.append(f'{rec["name"]} ({who})')
        rec["replied_at"] = today
    M.logout()
    state["seen_replies"] = sorted(seen)[-3000:]
    return replies, optouts, bounces


# ---------- sending ----------
def make(to, subject, body, reply_to_id=None):
    m = EmailMessage()
    m["From"] = f"Muatsem Hateem <{GUSER or 'preview@example.com'}>"
    m["To"] = to
    m["Subject"] = subject
    m["Date"] = formatdate(localtime=False)
    m["Message-ID"] = make_msgid(domain=domain(GUSER) if GUSER else "example.com")
    m["List-Unsubscribe"] = f"<mailto:{GUSER}?subject=unsubscribe>"
    if reply_to_id:
        m["In-Reply-To"] = reply_to_id; m["References"] = reply_to_id
    m.set_content(body)
    return m


def arabic(rec):
    return rec["category"] in ("mosque", "business", "community")


def main():
    if os.environ.get("GITHUB_EVENT_NAME") == "schedule" and state["runs"].get(today, {}).get("preview") is False:
        print("already ran today"); return
    replies, optouts, bounces = check_inbox()
    sent_today = sum(1 for r in contacts.values() if r.get("sent_at") == today or r.get("follow_at") == today)
    budget = max(0, PER_DAY - sent_today)

    jobs = []
    for e, r in sorted(contacts.items(), key=lambda x: x[1].get("sent_at", "")):
        if r["status"] == "sent" and e not in dnc and r.get("sent_at") and \
                (now.date() - datetime.fromisoformat(r["sent_at"]).date()).days >= FOLLOW_AFTER:
            s, b = TX.build_follow(r["lang"], r["name"], DONATE, SITE, arabic(r))
            jobs.append(("follow", e, s, b))
    jobs = jobs[:budget // 3]                       # follow-ups take at most a third of the day
    refill()
    while len(jobs) < budget and queue:
        c = queue.pop(0)
        if known(c["email"]) or any(j[1] == c["email"] or (domain(c["email"]) not in FREEMAIL and
                                                       domain(j[1]) == domain(c["email"])) for j in jobs):
            continue
        s, b = TX.build(c["lang"], c["category"], c["name"], DONATE, SITE, arabic(c))
        jobs.append(("new", c["email"], s, b, c))

    done_new, done_follow, failed = [], [], []
    if LIVE and jobs:
        S = smtplib.SMTP_SSL("smtp.gmail.com", 465)
        S.login(GUSER, GPASS)
        for j in jobs:
            kind, to, subj, body = j[:4]
            rec = contacts.get(to) or {}
            msg = make(to, subj, body, rec.get("msgid") if kind == "follow" else None)
            try:
                S.send_message(msg)
            except Exception as ex:
                failed.append(f"{to}: {str(ex)[:80]}")
                if kind == "new":
                    contacts[to] = {**j[4], "status": "failed", "sent_at": today}
                continue
            if kind == "new":
                contacts[to] = {**j[4], "status": "sent", "sent_at": today, "msgid": msg["Message-ID"]}
                done_new.append(contacts[to])
            else:
                rec.update(status="followed", follow_at=today, follow_msgid=msg["Message-ID"])
                done_follow.append(rec)
            save("contacts.json", contacts)
            time.sleep(20)
        S.quit()
    if not LIVE:                                    # preview: give the candidates back
        queue[:0] = [j[4] for j in jobs if j[0] == "new"]
    state["runs"][today] = {"new": len(done_new), "follow": len(done_follow), "preview": not LIVE}
    save("queue.json", queue); save("contacts.json", contacts); save("state.json", state)
    dnc_f.write_text("\n".join(sorted(dnc)) + "\n")
    report(jobs, done_new, done_follow, failed, replies, optouts, bounces)


# ---------- Telegram ----------
def tg(msg):
    tok = os.environ.get("TELEGRAM_BOT_TOKEN")
    if not tok:
        print(msg); return
    chat_f = ROOT / "stats/telegram_chat.txt"
    chat = os.environ.get("TELEGRAM_CHAT_ID") or (chat_f.read_text().strip() if chat_f.exists() else "")
    if not chat:
        ups = json.loads(urllib.request.urlopen(f"https://api.telegram.org/bot{tok}/getUpdates", timeout=30).read())["result"]
        ids = [x["message"]["chat"]["id"] for x in ups if "message" in x]
        if not ids:
            print("send /start to the bot"); print(msg); return
        chat = str(ids[-1]); chat_f.parent.mkdir(exist_ok=True); chat_f.write_text(chat)
    for i in range(0, len(msg), 3900):
        urllib.request.urlopen(urllib.request.Request(f"https://api.telegram.org/bot{tok}/sendMessage",
            data=urllib.parse.urlencode({"chat_id": chat, "text": msg[i:i + 3900], "disable_web_page_preview": "true"}).encode()), timeout=30)


def report(jobs, new, follow, failed, replies, optouts, bounces):
    total = sum(1 for r in contacts.values() if r["status"] in ("sent", "followed", "replied", "optout", "bounced"))
    nrep = sum(1 for r in contacts.values() if r["status"] == "replied")
    if not LIVE:
        sample = next((j for j in jobs if j[0] == "new"), None)
        t = ["📡 رادار الداعمين (تجربة، ما انبعت ولا إيميل)",
             f"لقيت {len([j for j in jobs if j[0] == 'new'])} جهة جديدة جاهزة لليوم:"]
        t += [f"• {j[4]['name']} ({j[4]['country']}, {j[4]['category']})" for j in jobs if j[0] == "new"]
        if sample:
            t += ["", "مثال على الإيميل:", f"إلى: {sample[1]}", f"الموضوع: {sample[2]}", "", sample[3]]
        t += ["", "لتشغيل الإرسال الحقيقي: ضيف GMAIL_ADDRESS و GMAIL_APP_PASSWORD بأسرار GitHub."]
        tg("\n".join(t)); return
    t = [f"📡 رادار الداعمين، {today}",
         f"✉️ انبعت اليوم: {len(new)} رسالة جديدة + {len(follow)} متابعة"]
    t += [f"• {r['name']} ({r['country']})" for r in new]
    if replies:
        t += ["", "💬 ردّوا عليك (افتح الجيميل وردّ عليهم بنفسك):"] + [f"• {x}" for x in replies]
    if optouts:
        t += ["", "🚫 طلبوا ما نراسلهم، وما رح نرجع نراسلهم:"] + [f"• {x}" for x in optouts]
    if bounces:
        t += ["", f"↩️ إيميلات رجعت (عنوان غلط): {len(bounces)}"]
    if failed:
        t += ["", "⚠️ ما انبعتت:"] + [f"• {x}" for x in failed[:5]]
    t += ["", f"المجموع لحد اليوم: {total} جهة، ردّ منهم {nrep}"]
    tg("\n".join(t))


if __name__ == "__main__":
    main()
