# herbert-kara F-Droid repo

مخزن F-Droid شخصی که به‌صورت خودکار از GitHub Releases اپ‌های `herbert-kara` تغذیه می‌شود.

**آدرس مخزن (در کلاینت F-Droid):**

```
https://herbert-kara.github.io/fdroid/repo
```

## چطور کار می‌کند

1. ورک‌فلو `.github/workflows/build-repo.yml` هر ۶ ساعت (و با هر دست‌کاری روی `apps.json`) اجرا می‌شود.
2. `scripts/fetch_apks.py` آخرین ریلیز هر مخزن را می‌گیرد، فایل‌های APK مطابق الگوهای `apps.json` را دانلود و با `SHA256SUMS.txt` (اگر باشد) چک می‌کند.
3. `scripts/write_metadata.py` فایل metadata هر اپ را از `apps.json` می‌سازد (اسم، توضیح، لایسنس، لینک منبع، چنج‌لاگ ریلیز).
4. `fdroid update --clean` همه APK‌های داخل `repo/` را ایندکس و با کلید مخزن امضا می‌کند.
5. `scripts/make_site.py` صفحه‌ی `public/index.html` + پوشه‌ی `public/repo/` را می‌سازد و روی GitHub Pages منتشر می‌شود.

اگر ریلیزی فایل مورد انتظار را نداشته باشد، جاب **قبل از انتشار** با خطا متوقف می‌شود تا مخزن خراب نشود.

## افزودن یا حذف اپ

فقط `apps.json` را ویرایش کنید:

```json
{
  "package": "com.example.app",
  "repo": "herbert-kara/SomeApp",
  "name": "SomeApp",
  "summary": "توضیح کوتاه",
  "description": "توضیح کامل",
  "license": "GPL-3.0-or-later",
  "source": "https://github.com/herbert-kara/SomeApp",
  "issue_tracker": "https://github.com/herbert-kara/SomeApp/issues",
  "author_name": "herbert-kara",
  "website": "https://github.com/herbert-kara/SomeApp",
  "categories": ["Internet"],
  "include_prerelease": true,
  "assets": [
    {"pattern": "_arm64-v8a\\.apk$", "abi": "arm64-v8a"}
  ]
}
```

⚠️ شرط لازم: APKها باید **همان کلید امضای فعلی اپ** را داشته باشند و package id درست نوشته شود. اگر اپ با کلید دیگری امضا شده باشد، کلاینت F-Droid آن را به‌عنوان به‌روزرسانی اپ نصب‌شده قبول نمی‌کند.

## امنیت و کلیدها

* کلید امضای مخزن (keystore) هرگز داخل مخزن نیست؛ به‌صورت Secret ذخیره می‌شود:
  `FDROID_KEYSTORE_B64`، `FDROID_KEYSTORE_PASS`، `FDROID_KEY_PASS`.
* پشتیبان کلید: `Z:\hermes\apps\fdroid-repo\.secrets\` (روی سیستم شخصی).
* اثر انگشت SHA-256 کلید مخزن در `fingerprint.txt` و در صفحه‌ی سایت نمایش داده می‌شود.

## اجرای دستی

Actions → **Build F-Droid repo** → *Run workflow* (تا ۳ دقیقه).
