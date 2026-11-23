"""QA ponsel MEGURU: Playwright Chromium 390×844 @3x lewat server lokal, mode demo (tanpa Firebase asli).

  python tools/qa_mobile.py                 # semua layar → qa/mobile/*.png + laporan konsol/aset rusak
  python tools/qa_mobile.py --screens       # juga perbarui tangkapan untuk halaman Platform (public/assets/app2/screens/)
  python tools/qa_mobile.py --only dashboard,control
  python tools/qa_mobile.py --desktop       # tambahan: 1440×900 untuk beberapa layar
"""
import argparse
import io
import json
import pathlib
import subprocess
import sys
import time
import urllib.request

from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "qa" / "mobile"
PORT = 5173
BASE = f"http://127.0.0.1:{PORT}/"

# (nama, hash, butuh login, gulir penuh)
SCREENS = [
    ("01-landing", "#/", False, True),
    ("02-login", "#/login", False, False),
    ("03-mesin", "#/mesin", False, True),
    ("04-platform", "#/platform", False, True),
    ("05-guide-publik", "#/guide", False, False),
    ("06-about-publik", "#/about", False, False),
    ("10-dashboard", "#/dashboard", True, True),
    ("11-control", "#/control", True, True),
    ("12-energy", "#/energy", True, True),
    ("13-production", "#/production", True, True),
    ("14-recipes", "#/recipes", True, False),
    ("15-impact", "#/impact", True, True),
    ("16-alerts", "#/alerts", True, False),
    ("17-maintenance", "#/maintenance", True, False),
    ("18-design", "#/design", True, True),
    ("19-guide", "#/guide", True, False),
    ("20-about", "#/about", True, False),
    ("21-profile", "#/profile", True, False),
    ("22-users", "#/users", True, False),
    ("23-menu", "#/dashboard", True, False),
]
PLATFORM_SHOTS = {"10-dashboard": "dashboard", "11-control": "control", "12-energy": "energy",
                  "16-alerts": "alerts", "19-guide": "guide", "15-impact": "impact"}


def server_up():
    try:
        urllib.request.urlopen(BASE, timeout=1)
        return True
    except Exception:
        return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--screens", action="store_true")
    ap.add_argument("--only", default="")
    ap.add_argument("--desktop", action="store_true")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    srv = None
    if not server_up():
        srv = subprocess.Popen([sys.executable, str(ROOT / "tools" / "serve.py")], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(40):
            if server_up():
                break
            time.sleep(.25)
    only = set(filter(None, a.only.split(",")))
    report = {}
    try:
        with sync_playwright() as p:
            br = p.chromium.launch()
            for login in (False, True):
                ctx = br.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=3, is_mobile=True, has_touch=True,
                                     locale="id-ID", service_workers="block")
                page = ctx.new_page()
                errs, bad = [], []
                page.on("console", lambda m: m.type in ("error", "warning") and errs.append(f"{m.type}: {m.text}"[:300]))
                page.on("pageerror", lambda e: errs.append(f"pageerror: {e}"[:300]))
                page.on("response", lambda r: r.status >= 400 and bad.append(f"{r.status} {r.url}"))
                page.on("requestfailed", lambda r: "googleapis" not in r.url and bad.append(f"FAILED {r.url} {r.failure}"))
                page.goto(BASE + ("?demo=1" if login else "?demo=guest") + "#/", wait_until="networkidle")
                page.wait_for_timeout(800)
                if login:  # nyalakan simulator & mulai satu batch agar layar hidup
                    page.goto(BASE + "#/control", wait_until="networkidle")
                    page.wait_for_timeout(1500)
                    btn = page.locator('[data-a="start"]')
                    if btn.count():
                        btn.first.click()
                        page.wait_for_timeout(900)
                        dlg = page.locator('.modal [data-act="ok"]')
                        if dlg.count():
                            dlg.first.click()
                        page.wait_for_timeout(9000)
                for name, h, need, full in SCREENS:
                    if need != login or (only and not any(o in name for o in only)):
                        continue
                    errs.clear(); bad.clear()
                    page.goto(BASE + h, wait_until="networkidle")
                    page.wait_for_timeout(2600 if "mesin" in name else 1600)
                    if name == "23-menu":
                        page.click("#btn-more")
                        page.wait_for_timeout(700)
                    # gulir agar elemen .rv muncul (reveal) lalu kembali ke atas
                    if full:
                        page.evaluate("""async () => { for (let y = 0; y < document.body.scrollHeight; y += 500) { scrollTo(0, y); await new Promise(r => setTimeout(r, 60)); } scrollTo(0, 0); }""")
                        page.wait_for_timeout(500)
                    over = page.evaluate("document.documentElement.scrollWidth - innerWidth")
                    broken = page.evaluate("[...document.images].filter(i => i.complete && i.naturalWidth === 0 && i.src).map(i => i.src)")
                    path = OUT / f"{name}.png"
                    page.screenshot(path=str(path), full_page=full)
                    report[name] = dict(errors=list(errs), bad=list(bad), overflowX=over, broken=broken)
                    if a.screens and name in PLATFORM_SHOTS:
                        png = page.screenshot(full_page=False)
                        im = Image.open(io.BytesIO(png)).convert("RGB")
                        im.thumbnail((390 * 1, 844 * 1), Image.LANCZOS)
                        d = ROOT / "public" / "assets" / "app2" / "screens"
                        d.mkdir(parents=True, exist_ok=True)
                        im.save(d / f"{PLATFORM_SHOTS[name]}.webp", quality=78, method=6)
                    print(f"{name:18s} err={len(errs)} bad={len(bad)} overflowX={over} broken={len(broken)}", flush=True)
                ctx.close()
            if a.desktop:
                ctx = br.new_context(viewport={"width": 1440, "height": 900}, service_workers="block")
                page = ctx.new_page()
                for name, h in (("90-desktop-landing", "?demo=guest#/"), ("91-desktop-dashboard", "?demo=1#/dashboard")):
                    page.goto(BASE + h, wait_until="networkidle")
                    page.wait_for_timeout(1800)
                    page.screenshot(path=str(OUT / f"{name}.png"))
                ctx.close()
            br.close()
    finally:
        if srv:
            srv.terminate()
    (OUT / "report.json").write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")
    print("laporan:", OUT / "report.json")


if __name__ == "__main__":
    main()
