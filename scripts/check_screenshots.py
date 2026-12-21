#!/usr/bin/env python3
"""Bounded, read-only PR screenshot availability & integrity checker.
Inspects data/catalog.json (or changed app slugs passed as CLI args) and reports
which apps already have local shots/maker shots vs App Store / Play Store / Web
URLs available for capture. Never writes to git or auto-deploys.
"""
import json
import os
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def check_itunes(app_id):
    url = f"https://itunes.apple.com/lookup?id={app_id}"
    try:
        with urllib.request.urlopen(url, timeout=8) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        res = (data.get("results") or [{}])[0]
        return len(res.get("screenshotUrls") or []) + len(res.get("ipadScreenshotUrls") or [])
    except Exception:
        return 0


def main():
    with open(ROOT / "data" / "catalog.json", encoding="utf-8") as f:
        catalog = json.load(f)

    targets = set(sys.argv[1:]) if len(sys.argv) > 1 else None
    apps = [a for a in catalog["apps"] if not targets or a["slug"] in targets]

    missing_assets = []
    with_shots = 0
    report_lines = ["| App | Local / Maker Shots | Store Links | Status |", "|---|---|---|---|"]

    for a in apps:
        local_count = 0
        for sh in a.get("shots", []):
            src = sh.get("src", "")
            if src.startswith("/"):
                fp = ROOT / src.lstrip("/")
                if not fp.exists():
                    missing_assets.append((a["slug"], src))
                else:
                    local_count += 1
        if a.get("shots"):
            with_shots += 1

        apple_ids = []
        play_ids = []
        for cl in a.get("ctaLinks", []):
            m_ios = re.search(r"apps\.apple\.com/.*/id(\d+)", cl["url"])
            if m_ios:
                apple_ids.append(m_ios.group(1))
            m_gp = re.search(r"play\.google\.com/store/apps/details\?id=([^&]+)", cl["url"])
            if m_gp:
                play_ids.append(m_gp.group(1))

        if targets:
            store_info = []
            for aid in apple_ids:
                cnt = check_itunes(aid)
                store_info.append(f"Apple id{aid}: {cnt} shots")
            for pid in play_ids:
                store_info.append(f"Play {pid}")
            status = "OK" if (local_count or store_info or a.get("officialUrl")) else "Needs review"
            report_lines.append(f"| `{a['slug']}` | {local_count} | {', '.join(store_info) or 'Web'} | {status} |")

    summary = [
        f"### AppShuk Screenshot Check (Read-Only)",
        f"- Catalog apps checked: **{len(apps)}**",
        f"- Apps with screenshots: **{with_shots}**",
        f"- Missing local screenshot files: **{len(missing_assets)}**",
    ]
    if targets:
        summary.extend(["", *report_lines])
    if missing_assets:
        summary.append("\nMissing files:")
        for slug, src in missing_assets:
            summary.append(f"- `{slug}` -> `{src}`")

    out_text = "\n".join(summary) + "\n"
    print(out_text)
    gh_summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if gh_summary:
        with open(gh_summary, "a", encoding="utf-8") as f:
            f.write(out_text)

    if missing_assets:
        sys.exit(1)


if __name__ == "__main__":
    main()
