#!/usr/bin/env python3
"""Build public/ : the exact tree that GitHub Pages serves.

/path on the site  ->  public/path
The F-Droid repo itself lives under public/repo/, so the repo URL that users
paste into the client is <site>/repo.
"""
import json
import os
import shutil
import datetime
import html as _html

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PUB = os.path.join(ROOT, "public")
REPO_URL = os.environ.get("FDROID_REPO_URL", "https://herbert-kara.github.io/fdroid/repo")
SITE_URL = REPO_URL[: -len("/repo")] if REPO_URL.endswith("/repo") else REPO_URL


def human(n):
    return f"{n/1048576:.1f} MB" if n and n > 1048576 else f"{max(n or 0, 1)/1024:.0f} KB"


def main():
    resolved = json.load(open(os.path.join(ROOT, "resolved.json"), encoding="utf-8"))
    fpr_file = os.path.join(ROOT, "fingerprint.txt")
    fpr = open(fpr_file, encoding="utf-8").read().strip() if os.path.exists(fpr_file) else ""

    if os.path.isdir(PUB):
        shutil.rmtree(PUB)
    os.makedirs(PUB)
    shutil.copytree(os.path.join(ROOT, "repo"), os.path.join(PUB, "repo"))
    if os.path.exists(fpr_file):
        shutil.copy(fpr_file, os.path.join(PUB, "fingerprint.txt"))

    cards = []
    for app in resolved["apps"]:
        meta = next((a for a in json.load(open(os.path.join(ROOT, "apps.json"), encoding="utf-8"))["apps"]
                     if a["package"] == app["package"]), {})
        links = "\n".join(
            f'<a class="dl" href="repo/{f["name"]}"><span class="abi">{f["abi"] or "apk"}</span>'
            f'<span class="meta">{human(f["size"])} · sha256 {f["sha256"][:12]}…</span>'
            f'<span class="btn">دانلود</span></a>'
            for f in app["files"]
        )
        badge = "پیش‌انتشار" if app.get("prerelease") else "پایدار"
        notes = (app.get("changelog") or "").strip()
        notes_html = ""
        if notes:
            if len(notes) > 900:
                notes = notes[:900].rstrip() + "\n..."
            notes_html = ('<details class="notes"><summary>تغییرات این نسخه</summary>'
                          f'<pre>{_html.escape(notes)}</pre></details>')
        cards.append(f"""
    <section class="card">
      <div class="head">
        <h3>{meta.get('name') or app['package'].split('.')[-1]}</h3>
        <span class="tag">{app['tag']} <em>{badge}</em></span>
      </div>
      <p class="pkg">{app['package']} · منتشرشده {str(app.get('published_at'))[:10]}</p>
      <p class="sum">{_html.escape(meta.get('summary',''))}</p>
      <div class="links">{links}</div>
      {notes_html}
      <p class="src">منبع: <a href="{app.get('html_url')}">{app['repo']}</a></p>
    </section>""")

    html = f"""<!DOCTYPE html>
<html lang="fa" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Herbert Kara — مخزن F-Droid</title>
<style>
  :root {{ color-scheme: dark; }}
  * {{ box-sizing: border-box; }}
  body {{ margin:0; padding:28px 18px 60px; font-family: "Vazirmatn", "Segoe UI", Tahoma, sans-serif;
        background:#0d1117; color:#e6edf3; line-height:1.75; }}
  .wrap {{ max-width: 820px; margin: 0 auto; }}
  h1 {{ font-size: 26px; margin:0 0 6px; }}
  h2 {{ font-size: 18px; margin:34px 0 12px; color:#7ee0b8; }}
  h3 {{ font-size: 18px; margin:0; }}
  p {{ margin:6px 0; color:#a9b4c0; }}
  .lead {{ color:#a9b4c0; margin-bottom: 18px; }}
  .box {{ background:#161b22; border:1px solid #26303b; border-radius:14px; padding:16px 18px; }}
  code, .mono {{ font-family: ui-monospace, Consolas, monospace; direction:ltr; display:inline-block; }}
  .url {{ font-size:15px; color:#7ee0b8; word-break: break-all; }}
  .fpr {{ font-size:12.5px; color:#c9d1d9; word-break: break-all; letter-spacing:.4px; }}
  .card {{ background:#161b22; border:1px solid #26303b; border-radius:14px; padding:16px 18px; margin:14px 0; }}
  .head {{ display:flex; justify-content:space-between; align-items:center; gap:10px; flex-wrap:wrap; }}
  .tag {{ background:#1f6feb22; border:1px solid #1f6feb55; color:#79c0ff; border-radius:999px;
         padding:2px 12px; font-size:13px; }}
  .tag em {{ font-style:normal; color:#8b949e; }}
  .pkg, .src {{ font-size:12.5px; color:#8b949e; }}
  .sum {{ color:#c9d1d9; font-size:14px; }}
  .links {{ display:flex; flex-direction:column; gap:8px; margin-top:12px; }}
  .dl {{ display:flex; align-items:center; gap:10px; text-decoration:none; color:#e6edf3;
        background:#0d1117; border:1px solid #26303b; border-radius:10px; padding:10px 12px; }}
  .dl:hover {{ border-color:#7ee0b8; }}
  .abi {{ font-family: ui-monospace, monospace; font-size:13px; color:#79c0ff; min-width:104px; direction:ltr; }}
  .meta {{ flex:1; font-size:11.5px; color:#8b949e; direction:ltr; text-align:left; }}
  .btn {{ background:#238636; color:#fff; border-radius:8px; padding:4px 14px; font-size:13px; }}
  ol {{ padding-right: 20px; }} li {{ margin:8px 0; color:#c9d1d9; }}
  details.notes summary {{ cursor:pointer; color:#7ee0b8; font-size:13.5px; margin-top:12px; }}
  details.notes pre {{ white-space:pre-wrap; font-family:inherit; font-size:12.8px; color:#a9b4c0;
                      background:#0d1117; border:1px solid #26303b; border-radius:10px;
                      padding:10px 12px; margin:8px 0 0; }}
  a {{ color:#79c0ff; }}
  footer {{ margin-top:34px; font-size:12px; color:#6e7681; text-align:center; }}
</style>
</head>
<body>
<div class="wrap">
  <h1>مخزن F-Droid شخصی herbert-kara</h1>
  <p class="lead">نسخه‌های جدید اپ‌ها به‌صورت خودکار از GitHub Releases برداشته و اینجا منتشر می‌شوند.</p>

  <div class="box">
    <p>آدرس مخزن (در کلاینت F-Droid اضافه کنید):</p>
    <p class="url mono">{REPO_URL}</p>
    <p style="margin-top:14px">اثر انگشت کلید امضا (SHA-256):</p>
    <p class="fpr mono">{fpr}</p>
  </div>

  <h2>افزودن مخزن در F-Droid</h2>
  <div class="box">
    <ol>
      <li>کلاینت F-Droid را باز کنید → <b>تنظیمات</b> → <b>مخازن</b> (Repositories)</li>
      <li><b>افزودن مخزن</b> → آدرس بالا را وارد کنید → افزودن</li>
      <li>اثر انگشت را با مقدار بالا مقایسه و تأیید کنید</li>
      <li>برگردید به تب «به‌روزرسانی‌ها» → مخزن را رفرش کنید</li>
    </ol>
    <p style="font-size:13px">اگر اپ را قبلاً از گیت‌هاب نصب کرده‌اید، چون کلید امضا یکی است، به‌عنوان «به‌روزرسانی» شناخته می‌شود.</p>
  </div>

  <h2>اپ‌ها ({len(resolved['apps'])})</h2>
{''.join(cards)}

  <footer>آخرین ساختهٔ مخزن: {resolved['generated'][:19]}Z</footer>
</div>
</body>
</html>
"""
    with open(os.path.join(PUB, "index.html"), "w", encoding="utf-8") as f:
        f.write(html)

    n_apk = sum(len(a["files"]) for a in resolved["apps"])
    total = sum(f["size"] for a in resolved["apps"] for f in a["files"])
    print(f"public/ ready: {len(resolved['apps'])} apps, {n_apk} apks, {human(total)}")


if __name__ == "__main__":
    main()
