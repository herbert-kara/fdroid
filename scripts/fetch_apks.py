#!/usr/bin/env python3
"""Fetch the newest matching APKs of every app listed in apps.json into repo/.

Design notes:
  * Pulls only *release assets*. Public repos work with the workflow token; a private
    fork repo (herbert-kara/ToolGram) needs GH_API_TOKEN and the api asset endpoint.
  * A release is accepted only when EVERY asset pattern of the app matches a
    distinct asset, otherwise we walk back to the previous release.  If no
    release qualifies for an app, the whole job fails loudly BEFORE anything is
    published, so a broken upstream release can never silently empty the repo.
  * Verifies SHA256SUMS.txt when the release ships one.
"""
import hashlib
import json
import os
import re
import sys
import urllib.request
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API = "https://api.github.com"


def log(msg):
    print(msg, flush=True)


def api_get(url, token=None):
    req = urllib.request.Request(url, headers={
        "Accept": "application/vnd.github+json",
        "User-Agent": "herbert-kara-fdroid-repo-builder",
        "X-GitHub-Api-Version": "2022-11-28",
        **({"Authorization": f"Bearer {token}"} if token else {}),
    })
    with urllib.request.urlopen(req, timeout=90) as r:
        return json.load(r)


def download(url, dest, token=None):
    # Accept: application/octet-stream makes the api.github.com asset endpoint return the
    # file bytes, which is the only way to pull assets of a PRIVATE fork repo.
    req = urllib.request.Request(url, headers={
        "User-Agent": "herbert-kara-fdroid-repo-builder",
        "Accept": "application/octet-stream",
        **({"Authorization": f"Bearer {token}"} if token else {}),
    })
    tmp = dest + ".part"
    h = hashlib.sha256()
    n = 0
    with urllib.request.urlopen(req, timeout=600) as r, open(tmp, "wb") as f:
        while True:
            chunk = r.read(1 << 20)
            if not chunk:
                break
            f.write(chunk)
            h.update(chunk)
            n += len(chunk)
    os.replace(tmp, dest)
    return n, h.hexdigest()


def pick_release(releases, patterns, allow_prerelease):
    for rel in releases:
        if rel.get("draft"):
            continue
        if rel.get("prerelease") and not allow_prerelease:
            continue
        assets = rel.get("assets", [])
        picked = []
        used = set()
        ok = True
        for p in patterns:
            rx = re.compile(p)
            hit = None
            for a in assets:
                if a["name"] in used:
                    continue
                if rx.search(a["name"]):
                    hit = a
                    break
            if hit is None:
                ok = False
                break
            used.add(hit["name"])
            picked.append(hit)
        if ok and picked:
            return rel, picked
    return None, None


def parse_sha256sums(path):
    out = {}
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            m = re.match(r"^([0-9a-fA-F]{64})\s+\*?(.+?)\s*$", line)
            if m:
                out[os.path.basename(m.group(2))] = m.group(1).lower()
    return out


def main():
    cfg = json.load(open(os.path.join(ROOT, "apps.json"), encoding="utf-8"))
    token = os.environ.get("GITHUB_TOKEN") or None
    api_token = os.environ.get("GH_API_TOKEN") or token
    repo_dir = os.path.join(ROOT, "repo")
    os.makedirs(repo_dir, exist_ok=True)
    for f in os.listdir(repo_dir):
        if f.endswith(".apk"):
            os.remove(os.path.join(repo_dir, f))

    resolved = {"generated": datetime.now(timezone.utc).isoformat(), "apps": []}
    failures = []

    for app in cfg["apps"]:
        repo = app["repo"]
        patterns = [a["pattern"] for a in app["assets"]]
        try:
            releases = api_get(f"{API}/repos/{repo}/releases?per_page=50", api_token)
        except Exception as e:  # noqa: BLE001
            failures.append(f"{repo}: cannot list releases ({e})")
            continue
        rel, picked = pick_release(releases, patterns, app.get("include_prerelease", True))
        if rel is None:
            failures.append(f"{repo}: no release has all of {patterns}")
            continue

        log(f"== {app['package']} <- {repo} release {rel['tag_name']} "
            f"({'prerelease' if rel.get('prerelease') else 'stable'}, published {rel.get('published_at')})")

        sums = {}
        sum_asset = next((a for a in rel["assets"] if a["name"] == "SHA256SUMS.txt"), None)
        if sum_asset:
            try:
                download(sum_asset.get("url") or sum_asset["browser_download_url"], os.path.join(repo_dir, "SHA256SUMS.txt"), token)
                sums = parse_sha256sums(os.path.join(repo_dir, "SHA256SUMS.txt"))
                os.remove(os.path.join(repo_dir, "SHA256SUMS.txt"))
            except Exception as e:  # noqa: BLE001
                log(f"   (warning) could not use SHA256SUMS.txt: {e}")

        entry = {
            "package": app["package"],
            "repo": repo,
            "tag": rel["tag_name"],
            "release_name": rel.get("name") or rel["tag_name"],
            "published_at": rel.get("published_at"),
            "prerelease": bool(rel.get("prerelease")),
            "html_url": rel.get("html_url"),
            "changelog": (rel.get("body") or "").strip()[:1500],
            "files": [],
        }
        for asset, spec in zip(picked, app["assets"]):
            name = asset["name"]
            dest = os.path.join(repo_dir, name)
            log(f"   downloading {name} ({asset['size']/1048576:.1f} MiB)")
            size, sha = download(asset.get("url") or asset["browser_download_url"], dest, token)
            want = sums.get(name)
            if want and want != sha:
                failures.append(f"{repo}/{name}: sha256 mismatch (expected {want}, got {sha})")
                break
            entry["files"].append({
                "name": name,
                "abi": spec.get("abi"),
                "size": size,
                "sha256": sha,
                "source_url": asset["browser_download_url"],
            })
        resolved["apps"].append(entry)

    with open(os.path.join(ROOT, "resolved.json"), "w", encoding="utf-8") as f:
        json.dump(resolved, f, ensure_ascii=False, indent=2)

    if failures:
        log("\nFAILED:")
        for f_ in failures:
            log("  - " + f_)
        sys.exit(1)

    log("\nAll apps resolved:")
    for a in resolved["apps"]:
        log(f"  {a['package']:28} {a['tag']:20} {len(a['files'])} apk")


if __name__ == "__main__":
    main()
