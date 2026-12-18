"""Screenshots of new pages for the daily Telegram report.
Published = page files added to main in the last day. Pending = pages waiting in the new-pages PR."""
import json, subprocess, time, uuid, urllib.request
from pathlib import Path

def sh(*a, cwd=None):
    return subprocess.run(a, cwd=cwd, capture_output=True, text=True).stdout

def send_photo(token, chat, png, caption):
    b = uuid.uuid4().hex
    body = (f'--{b}\r\nContent-Disposition: form-data; name="chat_id"\r\n\r\n{chat}\r\n'
            f'--{b}\r\nContent-Disposition: form-data; name="caption"\r\n\r\n{caption}\r\n'
            f'--{b}\r\nContent-Disposition: form-data; name="photo"; filename="p.png"\r\nContent-Type: image/png\r\n\r\n').encode()
    body += png.read_bytes() + f"\r\n--{b}--\r\n".encode()
    req = urllib.request.Request(f"https://api.telegram.org/bot{token}/sendPhoto", data=body,
                                 headers={"Content-Type": f"multipart/form-data; boundary={b}"})
    urllib.request.urlopen(req, timeout=60)

def run(root, token, chat, base="https://ninepeopleonetent.org", header=None):
    root = Path(root)
    sh("git", "fetch", "-q", "--deepen=100", "origin", "main", cwd=root)
    sh("git", "fetch", "-q", "origin", "new-pages:refs/remotes/origin/new-pages", cwd=root)
    main_files = {str(p.relative_to(root)) for p in (root / "content/pages").rglob("*.json")}
    pending = [f for f in sh("git", "ls-tree", "-r", "--name-only", "origin/new-pages", "content/pages", cwd=root).split()
               if f.endswith(".json") and f not in main_files]
    published = {f for f in sh("git", "log", "--since=26 hours ago", "--diff-filter=A", "--name-only", "--format=",
                              "--", "content/pages", cwd=root).split() if f in main_files}
    items = [(f, "✅ انتشرت على الموقع") for f in sorted(published)] + [(f, "⏳ بانتظار موافقتك") for f in pending]
    if not items:
        return 0
    if header:
        header(f"📸 صور الصفحات الجديدة ({len(items)}):")
    src = root
    if pending:
        src = Path("/tmp/np")
        sh("git", "worktree", "add", "-f", str(src), "origin/new-pages", cwd=root)
    sh("python", str(src / "scripts/build.py"))
    srv = subprocess.Popen(["python", "-m", "http.server", "8765", "-d", str(src / "site")],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(2)
    sent = 0
    try:
        for f, label in items[:10]:
            p = json.loads((src / f).read_text())
            png = Path(f"/tmp/shot-{sent}.png")
            subprocess.run(["google-chrome", "--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars",
                            "--window-size=430,1500", "--virtual-time-budget=4000", f"--screenshot={png}",
                            f"http://localhost:8765/{p['slug']}/"], capture_output=True, timeout=90)
            if not png.exists():
                continue
            link = f"{base}/{p['slug']}/" if label.startswith("✅") else "https://github.com/muatseemhateem-blip/ninepeopleonetent/pulls"
            send_photo(token, chat, png, f"{label}\n{p.get('title', '')}\n{link}"[:1000])
            sent += 1
    finally:
        srv.terminate()
    return sent
