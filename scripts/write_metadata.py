#!/usr/bin/env python3
"""Write metadata/<package>.yml for every app from apps.json (+ release notes).

The APKs are already sitting in repo/ (fetch_apks.py), so `fdroid update` only
needs the descriptive metadata: it indexes everything it finds in repo/ and
merges in these fields.  No `Binaries:` field is used -- that is only for apps
whose APKs are hosted somewhere else.
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BANNED = ('\t',)


def block(text, key):
    lines = [l.rstrip() for l in str(text).replace('\r\n', '\n').split('\n')]
    while lines and not lines[-1]:
        lines.pop()
    if not lines:
        return []
    out = [f"{key}: |-"]
    out += ["  " + l if l else "" for l in lines]
    return out


def main():
    apps = json.load(open(os.path.join(ROOT, "apps.json"), encoding="utf-8"))["apps"]
    resolved = json.load(open(os.path.join(ROOT, "resolved.json"), encoding="utf-8"))
    by_pkg = {a["package"]: a for a in resolved["apps"]}

    os.makedirs(os.path.join(ROOT, "metadata"), exist_ok=True)
    for app in apps:
        rel = by_pkg.get(app["package"])
        if not rel:
            print(f"!! {app['package']} not in resolved.json, no metadata written")
            continue
        out = [f"AutoName: {app['name']}",
               f"Summary: {app['summary'][:80]}",
               f"Categories: [{', '.join(app.get('categories', ['Internet']))}]",
               f"License: {app.get('license', 'Unknown')}"]
        for key, cfg in (("AuthorName", "author_name"), ("WebSite", "website"),
                         ("SourceCode", "source"), ("IssueTracker", "issue_tracker")):
            if app.get(cfg):
                out.append(f"{key}: {app[cfg]}")
        if app.get("description"):
            out += block(app["description"], "Description")
        # NOTE: fdroidserver requires Changelog to be an http(s) link, so the
        # release notes are rendered on the web page instead (make_site.py).
        path = os.path.join(ROOT, "metadata", f"{app['package']}.yml")
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(out) + "\n")
        print(f"wrote metadata/{app['package']}.yml  ({rel['tag']})")


if __name__ == "__main__":
    main()
